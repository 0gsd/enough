//! The text rules the original takes from its language, written out: what counts as a space
//! (C:reliance/what-is-a-space), where a line ends (C:reliance/lines-end-at), numbers read from
//! text (C:reliance/number-from-text, C:reliance/fraction-from-text), numbers written as text
//! (C:reliance/number-as-text), the quoted form of a text (C:reliance/printed-form) and paths
//! written the POSIX way (C:reliance/path-written).

use crate::bigint::{BigInt, MAX_STR_DIGITS};

/// Python's white space: Unicode space separators and bidirectional whitespace, U+001C..U+001F included.
pub fn is_py_space(c: char) -> bool {
    matches!(
        c as u32,
        0x09..=0x0D
            | 0x1C..=0x20
            | 0x85
            | 0xA0
            | 0x1680
            | 0x2000..=0x200A
            | 0x2028
            | 0x2029
            | 0x202F
            | 0x205F
            | 0x3000
    )
}

pub fn py_strip(s: &str) -> &str {
    s.trim_matches(is_py_space)
}

pub fn py_rstrip(s: &str) -> &str {
    s.trim_end_matches(is_py_space)
}

/// str.splitlines(): breaks at LF, CR, CR LF (one break), VT, FF, U+001C..U+001E, U+0085,
/// U+2028 and U+2029; the breaks are dropped and a final break makes no empty last line.
pub fn splitlines(s: &str) -> Vec<&str> {
    let mut out: Vec<&str> = Vec::new();
    let mut start = 0usize;
    let mut iter = s.char_indices().peekable();
    while let Some((i, c)) = iter.next() {
        let is_break = matches!(
            c,
            '\n' | '\r' | '\u{0B}' | '\u{0C}' | '\u{1C}' | '\u{1D}' | '\u{1E}' | '\u{85}' | '\u{2028}' | '\u{2029}'
        );
        if is_break {
            out.push(&s[start..i]);
            let mut next = i + c.len_utf8();
            if c == '\r' {
                if let Some(&(_, '\n')) = iter.peek() {
                    iter.next();
                    next += 1;
                }
            }
            start = next;
        }
    }
    if start < s.len() {
        out.push(&s[start..]);
    }
    out
}

/// The first code point of each block of ten Unicode decimal digits (category Nd, Unicode 15.1).
const DIGIT_ZEROS: &[u32] = &[
    0x0030, 0x0660, 0x06F0, 0x07C0, 0x0966, 0x09E6, 0x0A66, 0x0AE6, 0x0B66, 0x0BE6, 0x0C66, 0x0CE6,
    0x0D66, 0x0DE6, 0x0E50, 0x0ED0, 0x0F20, 0x1040, 0x1090, 0x17E0, 0x1810, 0x1946, 0x19D0, 0x1A80,
    0x1A90, 0x1B50, 0x1BB0, 0x1C40, 0x1C50, 0xA620, 0xA8D0, 0xA900, 0xA9D0, 0xA9F0, 0xAA50, 0xABF0,
    0xFF10, 0x104A0, 0x10D30, 0x11066, 0x110F0, 0x11136, 0x111D0, 0x112F0, 0x11450, 0x114D0,
    0x11650, 0x116C0, 0x11730, 0x118E0, 0x11950, 0x11C50, 0x11D50, 0x11DA0, 0x11F50, 0x16A60,
    0x16AC0, 0x16B50, 0x1D7CE, 0x1D7D8, 0x1D7E2, 0x1D7EC, 0x1D7F6, 0x1E140, 0x1E2F0, 0x1E4F0,
    0x1E950, 0x1FBF0,
];

/// The value of a decimal digit of any script.
pub fn decimal_value(c: char) -> Option<u32> {
    let v = c as u32;
    for &z in DIGIT_ZEROS {
        if v >= z && v <= z + 9 {
            return Some(v - z);
        }
    }
    None
}

/// What Python does before reading a number: white space becomes ' ', a decimal digit of any
/// script becomes its ASCII digit, any other character outside ASCII becomes '?' (refused).
fn transform_numeric(s: &str) -> Vec<char> {
    s.chars()
        .map(|c| {
            if is_py_space(c) {
                ' '
            } else if let Some(d) = decimal_value(c) {
                char::from(b'0' + d as u8)
            } else if c.is_ascii() {
                c
            } else {
                '?'
            }
        })
        .collect()
}

/// int(text): spaces around, a sign, single underscores between digits, leading zeros and
/// the decimal digits of any script; None is Python's ValueError (the 4300-digit limit included).
pub fn int_from_text(s: &str) -> Option<BigInt> {
    let t = transform_numeric(s);
    let mut a = 0usize;
    let mut b = t.len();
    while a < b && t[a] == ' ' {
        a += 1;
    }
    while b > a && t[b - 1] == ' ' {
        b -= 1;
    }
    let mut i = a;
    let mut neg = false;
    if i < b && (t[i] == '+' || t[i] == '-') {
        neg = t[i] == '-';
        i += 1;
    }
    if i >= b || !t[i].is_ascii_digit() {
        return None;
    }
    let mut digits = String::new();
    let mut prev_underscore = false;
    while i < b {
        let c = t[i];
        if c.is_ascii_digit() {
            digits.push(c);
            prev_underscore = false;
        } else if c == '_' {
            if prev_underscore {
                return None;
            }
            prev_underscore = true;
        } else {
            return None;
        }
        i += 1;
    }
    if prev_underscore {
        return None;
    }
    if digits.len() > MAX_STR_DIGITS {
        return None;
    }
    Some(BigInt::from_ascii_digits(&digits, neg))
}

/// float(text): spaces around, a sign, underscores between digits, an exponent, and the words
/// nan, inf and infinity in any case; None is Python's ValueError.
pub fn float_from_text(s: &str) -> Option<f64> {
    let t: String = transform_numeric(s).into_iter().collect();
    let t = t.trim_matches(' ');
    if t.is_empty() {
        return None;
    }
    let tc: Vec<char> = t.chars().collect();
    for (i, &c) in tc.iter().enumerate() {
        if c == '_' {
            let ok = i > 0 && i + 1 < tc.len() && tc[i - 1].is_ascii_digit() && tc[i + 1].is_ascii_digit();
            if !ok {
                return None;
            }
        }
    }
    let clean: String = tc.iter().filter(|&&c| c != '_').collect();
    let (sign, body): (&str, &str) = if clean.starts_with('+') || clean.starts_with('-') {
        (&clean[..1], &clean[1..])
    } else {
        ("", &clean[..])
    };
    let lower = body.to_ascii_lowercase();
    if lower == "inf" || lower == "infinity" {
        return Some(if sign == "-" { f64::NEG_INFINITY } else { f64::INFINITY });
    }
    if lower == "nan" {
        return Some(if sign == "-" { -f64::NAN } else { f64::NAN });
    }
    let bc: Vec<char> = body.chars().collect();
    let mut i = 0usize;
    let mut nd = 0usize;
    while i < bc.len() && bc[i].is_ascii_digit() {
        i += 1;
        nd += 1;
    }
    if i < bc.len() && bc[i] == '.' {
        i += 1;
        while i < bc.len() && bc[i].is_ascii_digit() {
            i += 1;
            nd += 1;
        }
    }
    if nd == 0 {
        return None;
    }
    if i < bc.len() && (bc[i] == 'e' || bc[i] == 'E') {
        i += 1;
        if i < bc.len() && (bc[i] == '+' || bc[i] == '-') {
            i += 1;
        }
        let st = i;
        while i < bc.len() && bc[i].is_ascii_digit() {
            i += 1;
        }
        if i == st {
            return None;
        }
    }
    if i != bc.len() {
        return None;
    }
    clean.parse::<f64>().ok()
}

/// A rough str.isprintable(): false for controls, format characters, separators other than
/// the space, private use and the non-characters most likely met.
fn is_printable(c: char) -> bool {
    let v = c as u32;
    let not = v < 0x20
        || (0x7f..=0xa0).contains(&v)
        || v == 0xad
        || (0x0600..=0x0605).contains(&v)
        || v == 0x061c
        || v == 0x06dd
        || v == 0x070f
        || v == 0x08e2
        || v == 0x1680
        || v == 0x180e
        || (0x2000..=0x200f).contains(&v)
        || (0x2028..=0x202f).contains(&v)
        || (0x205f..=0x206f).contains(&v)
        || v == 0x3000
        || (0xd800..=0xf8ff).contains(&v)
        || v == 0xfeff
        || (0xfff9..=0xfffb).contains(&v)
        || v == 0xfffe
        || v == 0xffff
        || v == 0x110bd
        || v == 0x110cd
        || (0x1bca0..=0x1bca3).contains(&v)
        || (0x1d173..=0x1d17a).contains(&v)
        || (0xe0000..=0xe0fff).contains(&v)
        || v >= 0xf0000;
    !not
}

/// The quoted form of a text, as Python's repr() gives it: single quotes, or double quotes
/// when it holds a single quote and no double one; backslash escapes for what cannot be shown.
pub fn py_repr_str(s: &str) -> String {
    let q = if s.contains('\'') && !s.contains('"') { '"' } else { '\'' };
    let mut out = String::new();
    out.push(q);
    for c in s.chars() {
        if c == '\\' {
            out.push_str("\\\\");
        } else if c == '\n' {
            out.push_str("\\n");
        } else if c == '\r' {
            out.push_str("\\r");
        } else if c == '\t' {
            out.push_str("\\t");
        } else if c == q {
            out.push('\\');
            out.push(c);
        } else if !is_printable(c) {
            let v = c as u32;
            if v <= 0xff {
                out.push_str(&format!("\\x{:02x}", v));
            } else if v <= 0xffff {
                out.push_str(&format!("\\u{:04x}", v));
            } else {
                out.push_str(&format!("\\U{:08x}", v));
            }
        } else {
            out.push(c);
        }
    }
    out.push(q);
    out
}

/// A fraction written as Python's repr() writes it: the fewest digits that read back, always
/// with a point or an exponent; the exponent form from 1e16 up and below 1e-4.
pub fn float_repr(x: f64) -> String {
    if x.is_nan() {
        return "nan".to_string();
    }
    if x.is_infinite() {
        return if x > 0.0 { "inf".to_string() } else { "-inf".to_string() };
    }
    if x == 0.0 {
        return if x.is_sign_negative() { "-0.0".to_string() } else { "0.0".to_string() };
    }
    let s = format!("{:e}", x);
    let (mant, exp_text) = match s.split_once('e') {
        Some((m, e)) => (m.to_string(), e.to_string()),
        None => (s.clone(), "0".to_string()),
    };
    let exp: i32 = exp_text.parse().unwrap_or(0);
    let neg = mant.starts_with('-');
    let mant: String = if neg { mant[1..].to_string() } else { mant };
    let digits: String = mant.chars().filter(|c| *c != '.').collect();
    let mut out = String::new();
    if neg {
        out.push('-');
    }
    if (-4..16).contains(&exp) {
        if exp >= 0 {
            let e = exp as usize;
            if digits.len() > e + 1 {
                out.push_str(&digits[..e + 1]);
                out.push('.');
                out.push_str(&digits[e + 1..]);
            } else {
                out.push_str(&digits);
                for _ in digits.len()..e + 1 {
                    out.push('0');
                }
                out.push_str(".0");
            }
        } else {
            out.push_str("0.");
            for _ in 0..((-exp - 1) as usize) {
                out.push('0');
            }
            out.push_str(&digits);
        }
    } else {
        out.push_str(&digits[..1]);
        if digits.len() > 1 {
            out.push('.');
            out.push_str(&digits[1..]);
        }
        out.push('e');
        out.push(if exp < 0 { '-' } else { '+' });
        out.push_str(&format!("{:02}", exp.abs()));
    }
    out
}

/// A path written the POSIX way, as pathlib writes it: repeated slashes and '.' parts dropped,
/// no trailing slash, a leading '//' kept, '.' for an empty path.
pub fn py_path(s: &str) -> String {
    let root = if s.starts_with("//") && !s.starts_with("///") {
        "//"
    } else if s.starts_with('/') {
        "/"
    } else {
        ""
    };
    let parts: Vec<&str> = s.split('/').filter(|p| !p.is_empty() && *p != ".").collect();
    let out = format!("{}{}", root, parts.join("/"));
    if out.is_empty() {
        ".".to_string()
    } else {
        out
    }
}
