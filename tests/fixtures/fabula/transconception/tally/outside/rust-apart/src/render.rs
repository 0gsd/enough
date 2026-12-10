//! Drawing the totals as rows with bars (C:component/render).

use std::collections::BTreeMap;

use crate::bigint::BigInt;
use crate::pytext;

/// The longest bar's length (C:setting/bar-width).
pub const BAR_WIDTH: u32 = 30;
/// The character bars are drawn with.
pub const BAR: &str = "#";

/// round(v * BAR_WIDTH / top) as Python computes it: the true quotient correctly rounded to a
/// binary double, then rounded half to even (C:reliance/division-gives-fraction,
/// C:reliance/halves-round-to-even); at least 1. Both numbers are positive, v <= top.
fn bar_length(v: &BigInt, top: &BigInt) -> usize {
    let n = v.mul_small(BAR_WIDTH);
    let mut r = n;
    let mut q: u128 = 0;
    while r >= *top {
        r = r.sub(top);
        q += 1;
    }
    // sixty bits of the fraction, then whether anything is left below them
    let mut f: u128 = 0;
    for _ in 0..60 {
        r = r.shl(1);
        f <<= 1;
        if r >= *top {
            r = r.sub(top);
            f |= 1;
        }
    }
    let sticky = !r.is_zero();
    let m: u128 = (q << 60) | f;
    let value: f64 = if m == 0 {
        0.0
    } else {
        let bits = 128 - m.leading_zeros();
        if bits <= 53 {
            (m as f64) / 2f64.powi(60)
        } else {
            let s = bits - 53;
            let mut hi = m >> s;
            let low = m & ((1u128 << s) - 1);
            let half = 1u128 << (s - 1);
            if low > half || (low == half && (sticky || (hi & 1) == 1)) {
                hi += 1;
            }
            (hi as f64) * 2f64.powi(s as i32 - 60)
        }
    };
    let rounded = value.round_ties_even();
    if rounded < 1.0 {
        1
    } else {
        rounded as usize
    }
}

/// The lines that draw a set of totals, one per name shown, in the order given: the name padded
/// to the longest name, two spaces, the total right-aligned to the widest total, two spaces, the
/// bar, trailing space removed. Totals of 0 are left out unless `show_all`; a total that is not
/// positive has no bar.
pub fn rows(totals: &BTreeMap<String, BigInt>, show_all: bool) -> Vec<String> {
    let shown: Vec<(&String, &BigInt)> = totals.iter().filter(|(_, v)| show_all || !v.is_zero()).collect();
    if shown.is_empty() {
        return Vec::new();
    }
    let width = shown.iter().map(|(k, _)| k.chars().count()).max().unwrap_or(0);
    let nums: Vec<String> = shown.iter().map(|(_, v)| v.to_py_string()).collect();
    let num_w = nums.iter().map(|s| s.chars().count()).max().unwrap_or(0);
    let mut top = BigInt::zero();
    for &(_, v) in &shown {
        if v.is_positive() && *v > top {
            top = v.clone();
        }
    }
    let mut out: Vec<String> = Vec::with_capacity(shown.len());
    for (i, &(k, v)) in shown.iter().enumerate() {
        let bar_n = if v.is_positive() { bar_length(v, &top) } else { 0 };
        let mut line = String::new();
        line.push_str(k);
        for _ in k.chars().count()..width {
            line.push(' ');
        }
        line.push_str("  ");
        for _ in nums[i].chars().count()..num_w {
            line.push(' ');
        }
        line.push_str(&nums[i]);
        line.push_str("  ");
        line.push_str(&BAR.repeat(bar_n));
        out.push(pytext::py_rstrip(&line).to_string());
    }
    out
}

/// What show prints when it has no rows.
pub fn empty_message(show_all: bool) -> String {
    if show_all {
        "nothing tallied yet".to_string()
    } else {
        "nothing tallied yet (or every total is 0; try --all)".to_string()
    }
}
