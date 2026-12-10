//! JSON as the original reads and writes it (C:reliance/json-read, C:reliance/json-written,
//! C:reliance/json-keys-sorted), written by hand: the standard library has none.
//! Read: white space is space, tab, LF and CR; NaN, Infinity and -Infinity are accepted; a
//! number without a fraction or exponent is a whole number of any size; a raw control character
//! in a string is refused; a key given twice keeps its last value (and its first place).
//! Written: ", " and ": " separators, everything outside printable ASCII escaped as \uXXXX
//! (lowercase hex, a surrogate pair past U+FFFF), Python's number forms.

use crate::bigint::{BigInt, MAX_STR_DIGITS};
use crate::pytext;

#[derive(Clone, Debug, PartialEq)]
pub enum Json {
    Null,
    Bool(bool),
    Int(BigInt),
    Float(f64),
    Str(String),
    Arr(Vec<Json>),
    Obj(Vec<(String, Json)>),
}

/// Why a value could not be taken: `Value` is an error the original catches (a value, key or
/// type error), `Crash` one it does not (its report is the text).
#[derive(Clone, Debug, PartialEq)]
pub enum Fail {
    Value,
    Crash(String),
}

/// Python's decoder gives up with a RecursionError near this depth.
const MAX_DEPTH: usize = 990;

struct Reader<'a> {
    s: &'a [char],
    i: usize,
}

/// json.loads of one line.
pub fn loads(text: &str) -> Result<Json, Fail> {
    let chars: Vec<char> = text.chars().collect();
    let mut r = Reader { s: &chars, i: 0 };
    r.ws();
    let v = r.value(0)?;
    r.ws();
    if r.i != r.s.len() {
        return Err(Fail::Value);
    }
    Ok(v)
}

fn too_deep() -> Fail {
    Fail::Crash("RecursionError: maximum recursion depth exceeded while decoding a JSON document".to_string())
}

impl<'a> Reader<'a> {
    fn at(&self, j: usize) -> Option<char> {
        self.s.get(j).copied()
    }

    fn peek(&self) -> Option<char> {
        self.at(self.i)
    }

    fn ws(&mut self) {
        while let Some(c) = self.peek() {
            if c == ' ' || c == '\t' || c == '\n' || c == '\r' {
                self.i += 1;
            } else {
                break;
            }
        }
    }

    fn lit(&mut self, word: &str) -> bool {
        let w: Vec<char> = word.chars().collect();
        if self.i + w.len() <= self.s.len() && self.s[self.i..self.i + w.len()] == w[..] {
            self.i += w.len();
            true
        } else {
            false
        }
    }

    fn value(&mut self, depth: usize) -> Result<Json, Fail> {
        let c = match self.peek() {
            None => return Err(Fail::Value),
            Some(c) => c,
        };
        match c {
            '"' => {
                self.i += 1;
                Ok(Json::Str(self.string()?))
            }
            '{' => {
                if depth >= MAX_DEPTH {
                    return Err(too_deep());
                }
                self.i += 1;
                self.object(depth + 1)
            }
            '[' => {
                if depth >= MAX_DEPTH {
                    return Err(too_deep());
                }
                self.i += 1;
                self.array(depth + 1)
            }
            'n' => {
                if self.lit("null") {
                    Ok(Json::Null)
                } else {
                    Err(Fail::Value)
                }
            }
            't' => {
                if self.lit("true") {
                    Ok(Json::Bool(true))
                } else {
                    Err(Fail::Value)
                }
            }
            'f' => {
                if self.lit("false") {
                    Ok(Json::Bool(false))
                } else {
                    Err(Fail::Value)
                }
            }
            'N' => {
                if self.lit("NaN") {
                    Ok(Json::Float(f64::NAN))
                } else {
                    Err(Fail::Value)
                }
            }
            'I' => {
                if self.lit("Infinity") {
                    Ok(Json::Float(f64::INFINITY))
                } else {
                    Err(Fail::Value)
                }
            }
            '-' => {
                if self.lit("-Infinity") {
                    Ok(Json::Float(f64::NEG_INFINITY))
                } else {
                    self.number()
                }
            }
            d if d.is_ascii_digit() => self.number(),
            _ => Err(Fail::Value),
        }
    }

    fn is_digit_at(&self, j: usize) -> bool {
        match self.at(j) {
            Some(c) => c.is_ascii_digit(),
            None => false,
        }
    }

    fn number(&mut self) -> Result<Json, Fail> {
        let start = self.i;
        let neg = self.peek() == Some('-');
        if neg {
            self.i += 1;
        }
        match self.peek() {
            Some('0') => {
                self.i += 1;
            }
            Some(c) if c.is_ascii_digit() => {
                while self.is_digit_at(self.i) {
                    self.i += 1;
                }
            }
            _ => return Err(Fail::Value),
        }
        let int_end = self.i;
        let mut is_float = false;
        if self.peek() == Some('.') && self.is_digit_at(self.i + 1) {
            self.i += 1;
            while self.is_digit_at(self.i) {
                self.i += 1;
            }
            is_float = true;
        }
        if self.peek() == Some('e') || self.peek() == Some('E') {
            let mut j = self.i + 1;
            if self.at(j) == Some('+') || self.at(j) == Some('-') {
                j += 1;
            }
            if self.is_digit_at(j) {
                self.i = j;
                while self.is_digit_at(self.i) {
                    self.i += 1;
                }
                is_float = true;
            }
        }
        if is_float {
            let text: String = self.s[start..self.i].iter().collect();
            Ok(Json::Float(text.parse::<f64>().unwrap_or(f64::NAN)))
        } else {
            let digit_start = if neg { start + 1 } else { start };
            let digits: String = self.s[digit_start..int_end].iter().collect();
            if digits.len() > MAX_STR_DIGITS {
                return Err(Fail::Value);
            }
            Ok(Json::Int(BigInt::from_ascii_digits(&digits, neg)))
        }
    }

    fn hex4(&mut self) -> Result<u32, Fail> {
        let mut v: u32 = 0;
        for k in 0..4 {
            let c = match self.at(self.i + k) {
                Some(c) => c,
                None => return Err(Fail::Value),
            };
            let d = match c.to_digit(16) {
                Some(d) => d,
                None => return Err(Fail::Value),
            };
            v = v * 16 + d;
        }
        self.i += 4;
        Ok(v)
    }

    /// A string's body; the opening quote is already read.
    fn string(&mut self) -> Result<String, Fail> {
        let mut out = String::new();
        loop {
            let c = match self.peek() {
                None => return Err(Fail::Value),
                Some(c) => c,
            };
            self.i += 1;
            if c == '"' {
                return Ok(out);
            }
            if (c as u32) < 0x20 {
                return Err(Fail::Value);
            }
            if c != '\\' {
                out.push(c);
                continue;
            }
            let e = match self.peek() {
                None => return Err(Fail::Value),
                Some(e) => e,
            };
            self.i += 1;
            match e {
                '"' => out.push('"'),
                '\\' => out.push('\\'),
                '/' => out.push('/'),
                'b' => out.push('\u{8}'),
                'f' => out.push('\u{c}'),
                'n' => out.push('\n'),
                'r' => out.push('\r'),
                't' => out.push('\t'),
                'u' => {
                    let u = self.hex4()?;
                    if (0xD800..=0xDBFF).contains(&u) && self.peek() == Some('\\') && self.at(self.i + 1) == Some('u') {
                        let save = self.i;
                        self.i += 2;
                        let lo = self.hex4()?;
                        if (0xDC00..=0xDFFF).contains(&lo) {
                            let cp = 0x10000 + ((u - 0xD800) << 10) + (lo - 0xDC00);
                            out.push(char::from_u32(cp).unwrap_or('\u{FFFD}'));
                        } else {
                            // a lone high surrogate; the escape after it is read on its own
                            self.i = save;
                            out.push('\u{FFFD}');
                        }
                    } else {
                        out.push(char::from_u32(u).unwrap_or('\u{FFFD}'));
                    }
                }
                _ => return Err(Fail::Value),
            }
        }
    }

    /// An object's members; the opening brace is already read.
    fn object(&mut self, depth: usize) -> Result<Json, Fail> {
        let mut items: Vec<(String, Json)> = Vec::new();
        self.ws();
        if self.peek() == Some('}') {
            self.i += 1;
            return Ok(Json::Obj(items));
        }
        loop {
            if self.peek() != Some('"') {
                return Err(Fail::Value);
            }
            self.i += 1;
            let key = self.string()?;
            self.ws();
            if self.peek() != Some(':') {
                return Err(Fail::Value);
            }
            self.i += 1;
            self.ws();
            let v = self.value(depth)?;
            match items.iter().position(|(k, _)| *k == key) {
                Some(p) => items[p].1 = v,
                None => items.push((key, v)),
            }
            self.ws();
            match self.peek() {
                Some(',') => {
                    self.i += 1;
                    self.ws();
                }
                Some('}') => {
                    self.i += 1;
                    return Ok(Json::Obj(items));
                }
                _ => return Err(Fail::Value),
            }
        }
    }

    /// An array's items; the opening bracket is already read.
    fn array(&mut self, depth: usize) -> Result<Json, Fail> {
        let mut items: Vec<Json> = Vec::new();
        self.ws();
        if self.peek() == Some(']') {
            self.i += 1;
            return Ok(Json::Arr(items));
        }
        loop {
            let v = self.value(depth)?;
            items.push(v);
            self.ws();
            match self.peek() {
                Some(',') => {
                    self.i += 1;
                    self.ws();
                }
                Some(']') => {
                    self.i += 1;
                    return Ok(Json::Arr(items));
                }
                _ => return Err(Fail::Value),
            }
        }
    }
}

impl Json {
    /// Looking up a key of an object: Err(Value) is the original's KeyError (a missing key)
    /// or TypeError (not an object).
    pub fn get(&self, key: &str) -> Result<&Json, Fail> {
        match self {
            Json::Obj(items) => match items.iter().find(|(k, _)| k == key) {
                Some((_, v)) => Ok(v),
                None => Err(Fail::Value),
            },
            _ => Err(Fail::Value),
        }
    }

    /// obj.get(key): None when the key is missing or its value is null.
    pub fn get_opt(&self, key: &str) -> Option<&Json> {
        match self {
            Json::Obj(items) => match items.iter().find(|(k, _)| k == key) {
                Some((_, Json::Null)) => None,
                Some((_, v)) => Some(v),
                None => None,
            },
            _ => None,
        }
    }
}

/// float(value) (C:reliance/conversions).
pub fn to_float(v: &Json) -> Result<f64, Fail> {
    match v {
        Json::Int(b) => {
            let f = b.to_f64();
            if f.is_infinite() {
                Err(Fail::Crash("OverflowError: int too large to convert to float".to_string()))
            } else {
                Ok(f)
            }
        }
        Json::Float(f) => Ok(*f),
        Json::Bool(b) => Ok(if *b { 1.0 } else { 0.0 }),
        Json::Str(s) => pytext::float_from_text(s).ok_or(Fail::Value),
        _ => Err(Fail::Value),
    }
}

/// int(value) (C:reliance/conversions): a fraction loses its part toward zero, yes is 1.
pub fn to_int(v: &Json) -> Result<BigInt, Fail> {
    match v {
        Json::Int(b) => Ok(b.clone()),
        Json::Float(f) => {
            if f.is_nan() {
                Err(Fail::Value)
            } else if f.is_infinite() {
                Err(Fail::Crash("OverflowError: cannot convert float infinity to integer".to_string()))
            } else {
                Ok(BigInt::from_f64_trunc(*f))
            }
        }
        Json::Bool(b) => Ok(BigInt::from_u64(if *b { 1 } else { 0 })),
        Json::Str(s) => pytext::int_from_text(s).ok_or(Fail::Value),
        _ => Err(Fail::Value),
    }
}

/// str(value): a text is itself, anything else its printed form (C:reliance/printed-form).
pub fn py_str(v: &Json) -> String {
    match v {
        Json::Str(s) => s.clone(),
        other => py_repr(other),
    }
}

/// repr(value), as Python prints the values JSON reads into.
pub fn py_repr(v: &Json) -> String {
    match v {
        Json::Null => "None".to_string(),
        Json::Bool(true) => "True".to_string(),
        Json::Bool(false) => "False".to_string(),
        Json::Int(b) => b.to_decimal(),
        Json::Float(f) => pytext::float_repr(*f),
        Json::Str(s) => pytext::py_repr_str(s),
        Json::Arr(a) => {
            let parts: Vec<String> = a.iter().map(py_repr).collect();
            format!("[{}]", parts.join(", "))
        }
        Json::Obj(o) => {
            let parts: Vec<String> = o
                .iter()
                .map(|(k, val)| format!("{}: {}", pytext::py_repr_str(k), py_repr(val)))
                .collect();
            format!("{{{}}}", parts.join(", "))
        }
    }
}

/// A text written as a JSON string, ensure_ascii as json.dumps does it.
pub fn json_str(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            '\u{8}' => out.push_str("\\b"),
            '\u{c}' => out.push_str("\\f"),
            ' '..='~' => out.push(c),
            _ => {
                let v = c as u32;
                if v > 0xffff {
                    let w = v - 0x10000;
                    let hi = 0xd800 + (w >> 10);
                    let lo = 0xdc00 + (w & 0x3ff);
                    out.push_str(&format!("\\u{:04x}\\u{:04x}", hi, lo));
                } else {
                    out.push_str(&format!("\\u{:04x}", v));
                }
            }
        }
    }
    out.push('"');
    out
}

/// A fraction as json.dumps writes it.
pub fn json_float(x: f64) -> String {
    if x.is_nan() {
        "NaN".to_string()
    } else if x.is_infinite() {
        if x > 0.0 {
            "Infinity".to_string()
        } else {
            "-Infinity".to_string()
        }
    } else {
        pytext::float_repr(x)
    }
}

/// json.dumps(value, sort_keys=True).
pub fn dumps(v: &Json) -> String {
    match v {
        Json::Null => "null".to_string(),
        Json::Bool(true) => "true".to_string(),
        Json::Bool(false) => "false".to_string(),
        Json::Int(b) => b.to_py_string(),
        Json::Float(f) => json_float(*f),
        Json::Str(s) => json_str(s),
        Json::Arr(a) => {
            let parts: Vec<String> = a.iter().map(dumps).collect();
            format!("[{}]", parts.join(", "))
        }
        Json::Obj(o) => {
            let mut sorted: Vec<&(String, Json)> = o.iter().collect();
            sorted.sort_by(|a, b| a.0.cmp(&b.0));
            let parts: Vec<String> = sorted.iter().map(|(k, val)| format!("{}: {}", json_str(k), dumps(val))).collect();
            format!("{{{}}}", parts.join(", "))
        }
    }
}
