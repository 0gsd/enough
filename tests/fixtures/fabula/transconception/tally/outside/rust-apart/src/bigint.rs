//! Whole numbers without limit (C:reliance/whole-numbers-unbounded), written by hand:
//! the standard library has none. Sign and magnitude, the magnitude in base 2^32 limbs,
//! least significant first, with no high zero limbs; zero is never negative.

use std::cmp::Ordering;

/// Python 3.13's default limit on the decimal digits of an int read from or written as text.
pub const MAX_STR_DIGITS: usize = 4300;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct BigInt {
    neg: bool,
    mag: Vec<u32>,
}

fn trim(mag: &mut Vec<u32>) {
    while let Some(&0) = mag.last() {
        mag.pop();
    }
}

fn mag_cmp(a: &[u32], b: &[u32]) -> Ordering {
    if a.len() != b.len() {
        return a.len().cmp(&b.len());
    }
    for i in (0..a.len()).rev() {
        if a[i] != b[i] {
            return a[i].cmp(&b[i]);
        }
    }
    Ordering::Equal
}

fn mag_add(a: &[u32], b: &[u32]) -> Vec<u32> {
    let n = a.len().max(b.len());
    let mut out: Vec<u32> = Vec::with_capacity(n + 1);
    let mut carry: u64 = 0;
    for i in 0..n {
        let x = *a.get(i).unwrap_or(&0) as u64;
        let y = *b.get(i).unwrap_or(&0) as u64;
        let s = x + y + carry;
        out.push((s & 0xffff_ffff) as u32);
        carry = s >> 32;
    }
    if carry > 0 {
        out.push(carry as u32);
    }
    trim(&mut out);
    out
}

/// a - b, where a >= b.
fn mag_sub(a: &[u32], b: &[u32]) -> Vec<u32> {
    let mut out: Vec<u32> = Vec::with_capacity(a.len());
    let mut borrow: i64 = 0;
    for i in 0..a.len() {
        let x = a[i] as i64;
        let y = *b.get(i).unwrap_or(&0) as i64;
        let mut d = x - y - borrow;
        if d < 0 {
            d += 1i64 << 32;
            borrow = 1;
        } else {
            borrow = 0;
        }
        out.push(d as u32);
    }
    trim(&mut out);
    out
}

fn mag_mul_add_small(mag: &mut Vec<u32>, mul: u32, add: u32) {
    let mut carry: u64 = add as u64;
    for limb in mag.iter_mut() {
        let p = (*limb as u64) * (mul as u64) + carry;
        *limb = (p & 0xffff_ffff) as u32;
        carry = p >> 32;
    }
    if carry > 0 {
        mag.push(carry as u32);
    }
    trim(mag);
}

fn mag_div_small(mag: &mut Vec<u32>, d: u32) -> u32 {
    let mut rem: u64 = 0;
    for i in (0..mag.len()).rev() {
        let cur = (rem << 32) | (mag[i] as u64);
        mag[i] = (cur / d as u64) as u32;
        rem = cur % d as u64;
    }
    trim(mag);
    rem as u32
}

impl BigInt {
    pub fn zero() -> BigInt {
        BigInt { neg: false, mag: Vec::new() }
    }

    pub fn from_u64(v: u64) -> BigInt {
        let mut mag = vec![(v & 0xffff_ffff) as u32, (v >> 32) as u32];
        trim(&mut mag);
        BigInt { neg: false, mag }
    }

    fn make(neg: bool, mag: Vec<u32>) -> BigInt {
        let neg = neg && !mag.is_empty();
        BigInt { neg, mag }
    }

    pub fn is_zero(&self) -> bool {
        self.mag.is_empty()
    }

    pub fn is_negative(&self) -> bool {
        self.neg
    }

    pub fn is_positive(&self) -> bool {
        !self.neg && !self.mag.is_empty()
    }

    pub fn neg(&self) -> BigInt {
        BigInt::make(!self.neg, self.mag.clone())
    }

    pub fn add(&self, o: &BigInt) -> BigInt {
        if self.neg == o.neg {
            return BigInt::make(self.neg, mag_add(&self.mag, &o.mag));
        }
        match mag_cmp(&self.mag, &o.mag) {
            Ordering::Equal => BigInt::zero(),
            Ordering::Greater => BigInt::make(self.neg, mag_sub(&self.mag, &o.mag)),
            Ordering::Less => BigInt::make(o.neg, mag_sub(&o.mag, &self.mag)),
        }
    }

    pub fn sub(&self, o: &BigInt) -> BigInt {
        self.add(&o.neg())
    }

    pub fn mul_small(&self, m: u32) -> BigInt {
        let mut mag = self.mag.clone();
        mag_mul_add_small(&mut mag, m, 0);
        BigInt::make(self.neg, mag)
    }

    /// Shifted left by `bits` bits (multiplied by 2^bits).
    pub fn shl(&self, bits: usize) -> BigInt {
        if self.mag.is_empty() {
            return self.clone();
        }
        let limbs = bits / 32;
        let b = (bits % 32) as u32;
        let mut out: Vec<u32> = vec![0u32; limbs];
        if b == 0 {
            out.extend_from_slice(&self.mag);
        } else {
            let mut carry: u32 = 0;
            for &l in &self.mag {
                out.push((l << b) | carry);
                carry = l >> (32 - b);
            }
            if carry > 0 {
                out.push(carry);
            }
        }
        trim(&mut out);
        BigInt::make(self.neg, out)
    }

    /// From ASCII decimal digits only (the caller has checked them).
    pub fn from_ascii_digits(digits: &str, neg: bool) -> BigInt {
        let bytes = digits.as_bytes();
        let mut mag: Vec<u32> = Vec::new();
        let mut i = 0;
        while i < bytes.len() {
            let end = (i + 9).min(bytes.len());
            let mut chunk: u32 = 0;
            let mut mul: u32 = 1;
            for &c in &bytes[i..end] {
                chunk = chunk * 10 + (c.wrapping_sub(b'0') as u32 % 10);
                mul *= 10;
            }
            mag_mul_add_small(&mut mag, mul, chunk);
            i = end;
        }
        BigInt::make(neg, mag)
    }

    /// The decimal digits, with a minus sign when negative; no limit.
    pub fn to_decimal(&self) -> String {
        if self.mag.is_empty() {
            return "0".to_string();
        }
        let mut m = self.mag.clone();
        let mut chunks: Vec<u32> = Vec::new();
        while !m.is_empty() {
            chunks.push(mag_div_small(&mut m, 1_000_000_000));
        }
        let mut s = String::new();
        if self.neg {
            s.push('-');
        }
        let last = chunks.len() - 1;
        s.push_str(&chunks[last].to_string());
        for c in chunks[..last].iter().rev() {
            s.push_str(&format!("{:09}", c));
        }
        s
    }

    /// The decimal form as Python's str() gives it, refusing (as Python does, with an
    /// uncaught ValueError) a number of more than 4300 digits.
    pub fn to_py_string(&self) -> String {
        let s = self.to_decimal();
        let digits = if self.neg { s.len() - 1 } else { s.len() };
        if digits > MAX_STR_DIGITS {
            crate::crash(
                "ValueError: Exceeds the limit (4300 digits) for integer string conversion; \
                 use sys.set_int_max_str_digits() to increase the limit",
            );
        }
        s
    }

    /// The sign shown always, as Python's format spec "+d" gives it.
    pub fn to_signed_string(&self) -> String {
        let s = self.to_py_string();
        if self.neg {
            s
        } else {
            format!("+{}", s)
        }
    }

    /// A finite fraction converted to a whole number, the fraction dropped toward zero.
    pub fn from_f64_trunc(x: f64) -> BigInt {
        let t = x.trunc();
        if t == 0.0 || !t.is_finite() {
            return BigInt::zero();
        }
        let neg = t < 0.0;
        let a = t.abs();
        if a < 18446744073709551616.0 {
            let mut b = BigInt::from_u64(a as u64);
            b.neg = neg && !b.mag.is_empty();
            return b;
        }
        let bits = a.to_bits();
        let exp = ((bits >> 52) & 0x7ff) as i64;
        let mant = (bits & ((1u64 << 52) - 1)) | (1u64 << 52);
        let shift = exp - 1075;
        let mut b = BigInt::from_u64(mant);
        if shift > 0 {
            b = b.shl(shift as usize);
        }
        b.neg = neg && !b.mag.is_empty();
        b
    }

    /// The nearest fraction (correctly rounded); infinite when too large to hold.
    pub fn to_f64(&self) -> f64 {
        self.to_decimal().parse::<f64>().unwrap_or(f64::INFINITY)
    }

    pub fn eq_u64(&self, v: u64) -> bool {
        *self == BigInt::from_u64(v)
    }
}

impl Ord for BigInt {
    fn cmp(&self, o: &BigInt) -> Ordering {
        match (self.neg, o.neg) {
            (false, true) => Ordering::Greater,
            (true, false) => Ordering::Less,
            (false, false) => mag_cmp(&self.mag, &o.mag),
            (true, true) => mag_cmp(&o.mag, &self.mag),
        }
    }
}

impl PartialOrd for BigInt {
    fn partial_cmp(&self, o: &BigInt) -> Option<Ordering> {
        Some(self.cmp(o))
    }
}
