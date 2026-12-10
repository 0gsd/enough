//! The ledger: where it lives, reading it, appending to it, undoing, and the totals.
//! (C:component/ledger: ledger_path, read, add, undo, totals, LedgerError, the ledger line.)

use std::collections::BTreeMap;
use std::fmt;
use std::fs;
use std::io::{ErrorKind, Write};
use std::time::{SystemTime, UNIX_EPOCH};

use crate::bigint::BigInt;
use crate::json::{self, Fail, Json};
use crate::pytext;

/// The one error tally raises on purpose; its message is shown to the user as it is.
#[derive(Clone, Debug, PartialEq)]
pub struct LedgerError {
    pub message: String,
}

impl LedgerError {
    pub fn new(message: &str) -> LedgerError {
        LedgerError { message: message.to_string() }
    }
}

impl fmt::Display for LedgerError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.message)
    }
}

impl std::error::Error for LedgerError {}

/// One line of the ledger (C:structure/tally.ledger.Entry). `undoes` holds the value read as
/// it was found (null and a missing key are both None); entries this program writes hold a
/// whole number there.
#[derive(Clone, Debug, PartialEq)]
pub struct Entry {
    pub at: f64,
    pub name: String,
    pub delta: BigInt,
    pub undoes: Option<Json>,
}

fn time_now() -> f64 {
    match SystemTime::now().duration_since(UNIX_EPOCH) {
        Ok(d) => d.as_secs_f64(),
        Err(_) => 0.0,
    }
}

/// An operating-system error as Python reports it, for the uncaught-error report.
fn os_error(e: &std::io::Error, path: &str) -> String {
    let kind = match e.kind() {
        ErrorKind::NotFound => "FileNotFoundError",
        ErrorKind::PermissionDenied => "PermissionError",
        ErrorKind::AlreadyExists => "FileExistsError",
        ErrorKind::IsADirectory => "IsADirectoryError",
        ErrorKind::NotADirectory => "NotADirectoryError",
        _ => "OSError",
    };
    let text = e.to_string();
    let text = match text.find(" (os error") {
        Some(i) => text[..i].to_string(),
        None => text,
    };
    match e.raw_os_error() {
        Some(n) => format!("{}: [Errno {}] {}: {}", kind, n, text, pytext::py_repr_str(path)),
        None => format!("{}: {}: {}", kind, text, pytext::py_repr_str(path)),
    }
}

/// The home folder as os.path.expanduser("~") finds it: HOME when set, else the account's own
/// entry; a trailing slash dropped, "/" when nothing is left.
#[allow(deprecated)]
fn home_dir() -> String {
    let raw = match std::env::var_os("HOME") {
        Some(h) => h.to_string_lossy().into_owned(),
        None => match std::env::home_dir() {
            Some(p) => p.to_string_lossy().into_owned(),
            None => crate::crash("RuntimeError: Could not determine home directory."),
        },
    };
    let t = raw.trim_end_matches('/');
    if t.is_empty() {
        "/".to_string()
    } else {
        t.to_string()
    }
}

/// Another account's home folder, from the system's password file.
fn user_home(user: &str) -> Option<String> {
    let text = fs::read_to_string("/etc/passwd").ok()?;
    for line in text.lines() {
        if line.starts_with('#') {
            continue;
        }
        let fields: Vec<&str> = line.split(':').collect();
        if fields.len() >= 6 && fields[0] == user {
            return Some(fields[5].to_string());
        }
    }
    None
}

fn join(a: &str, b: &str) -> String {
    if a.ends_with('/') {
        format!("{}{}", a, b)
    } else {
        format!("{}/{}", a, b)
    }
}

/// Path.expanduser() of a path already written the POSIX way.
fn expand_user(p: &str) -> String {
    if !p.starts_with('~') {
        return p.to_string();
    }
    let (first, rest) = match p.find('/') {
        Some(i) => (&p[..i], &p[i..]),
        None => (p, ""),
    };
    let user = &first[1..];
    let home = if user.is_empty() {
        home_dir()
    } else {
        match user_home(user) {
            Some(h) => {
                let t = h.trim_end_matches('/').to_string();
                if t.is_empty() {
                    "/".to_string()
                } else {
                    t
                }
            }
            None => crate::crash("RuntimeError: Could not determine home directory."),
        }
    };
    if rest.is_empty() {
        pytext::py_path(&home)
    } else {
        pytext::py_path(&join(&home, &rest[1..]))
    }
}

/// The ledger's path: TALLY_FILE stripped and with ~ expanded when it is set and not blank,
/// else ~/.tally.jsonl (C:setting/tally-file).
pub fn ledger_path() -> String {
    if let Some(raw) = std::env::var_os("TALLY_FILE") {
        let raw = raw.to_string_lossy().into_owned();
        let s = pytext::py_strip(&raw);
        if !s.is_empty() {
            return expand_user(&pytext::py_path(s));
        }
    }
    pytext::py_path(&join(&home_dir(), ".tally.jsonl"))
}

/// One ledger line built from a JSON value; Err(Value) is "not a tally entry".
fn entry_from(obj: &Json) -> Result<Entry, Fail> {
    let at = json::to_float(obj.get("at")?)?;
    let name = json::py_str(obj.get("name")?);
    let delta = json::to_int(obj.get("delta")?)?;
    let undoes = obj.get_opt("undoes").cloned();
    Ok(Entry { at, name, delta, undoes })
}

/// Every entry of a ledger, in the order written; an empty list when the file does not exist.
pub fn read(path: &str) -> Result<Vec<Entry>, LedgerError> {
    match fs::metadata(path) {
        Ok(_) => {}
        Err(e) => match e.kind() {
            ErrorKind::PermissionDenied => crate::crash(&os_error(&e, path)),
            _ => return Ok(Vec::new()),
        },
    }
    let bytes = match fs::read(path) {
        Ok(b) => b,
        Err(e) => crate::crash(&os_error(&e, path)),
    };
    let text = match String::from_utf8(bytes) {
        Ok(t) => t,
        Err(e) => {
            let pos = e.utf8_error().valid_up_to();
            let byte = e.as_bytes().get(pos).copied().unwrap_or(0);
            crate::crash(&format!(
                "UnicodeDecodeError: 'utf-8' codec can't decode byte 0x{:02x} in position {}: invalid start byte",
                byte, pos
            ))
        }
    };
    let mut entries: Vec<Entry> = Vec::new();
    for (i, line) in pytext::splitlines(&text).into_iter().enumerate() {
        let n = i + 1;
        if pytext::py_strip(line).is_empty() {
            continue;
        }
        let built = match json::loads(line) {
            Ok(obj) => entry_from(&obj),
            Err(f) => Err(f),
        };
        match built {
            Ok(e) => entries.push(e),
            Err(Fail::Value) => {
                return Err(LedgerError::new(&format!("{}: line {} is not a tally entry", path, n)));
            }
            Err(Fail::Crash(report)) => crate::crash(&report),
        }
    }
    Ok(entries)
}

/// The ledger's format (C:interface/format.ledger-line): one JSON object, keys sorted,
/// without its line end.
pub fn ledger_line(e: &Entry) -> String {
    let mut s = format!(
        "{{\"at\": {}, \"delta\": {}, \"name\": {}",
        json::json_float(e.at),
        e.delta.to_py_string(),
        json::json_str(&e.name)
    );
    if let Some(u) = &e.undoes {
        s.push_str(", \"undoes\": ");
        s.push_str(&json::dumps(u));
    }
    s.push('}');
    s
}

fn parent_of(path: &str) -> Option<String> {
    match path.rfind('/') {
        None => None,
        Some(0) => Some("/".to_string()),
        Some(i) => Some(path[..i].to_string()),
    }
}

/// Appends one line, whole, in one write to a file opened for appending; the parent folders
/// are made first.
fn append(path: &str, e: &Entry) {
    let mut line = ledger_line(e);
    line.push('\n');
    if let Some(parent) = parent_of(path) {
        if let Err(err) = fs::create_dir_all(&parent) {
            crate::crash(&os_error(&err, &parent));
        }
    }
    let mut f = match fs::OpenOptions::new().append(true).create(true).open(path) {
        Ok(f) => f,
        Err(err) => crate::crash(&os_error(&err, path)),
    };
    let locked = f.lock().is_ok();
    if let Err(err) = f.write_all(line.as_bytes()) {
        crate::crash(&os_error(&err, path));
    }
    if locked {
        let _ = f.unlock();
    }
}

/// Appends one count to the ledger and returns the entry written.
pub fn add(path: &str, name: &str, delta: BigInt, now: Option<f64>) -> Result<Entry, LedgerError> {
    let name = pytext::py_strip(name);
    if name.is_empty() || name.chars().any(pytext::is_py_space) {
        return Err(LedgerError::new("a name is one word, with no spaces"));
    }
    if delta.is_zero() {
        return Err(LedgerError::new("adding 0 changes nothing"));
    }
    let at = match now {
        Some(t) if t != 0.0 => t,
        _ => time_now(),
    };
    let entry = Entry { at, name: name.to_string(), delta, undoes: None };
    append(path, &entry);
    Ok(entry)
}

/// Whether an undo entry's `undoes` names the entry at this place (Python's set membership:
/// a whole number, a fraction or a truth value equal to the place).
fn names_place(u: &Json, place: usize) -> bool {
    match u {
        Json::Int(b) => b.eq_u64(place as u64),
        Json::Float(f) => *f == place as f64,
        Json::Bool(b) => (if *b { 1 } else { 0 }) == place,
        _ => false,
    }
}

/// Cancels the latest entry that can be cancelled, by appending its opposite; returns that new
/// entry, or None when nothing is left to undo.
pub fn undo(path: &str, now: Option<f64>) -> Result<Option<Entry>, LedgerError> {
    let entries = read(path)?;
    let mut undone: Vec<&Json> = Vec::new();
    for e in &entries {
        if let Some(u) = &e.undoes {
            match u {
                Json::Arr(_) => crate::crash("TypeError: unhashable type: 'list'"),
                Json::Obj(_) => crate::crash("TypeError: unhashable type: 'dict'"),
                _ => undone.push(u),
            }
        }
    }
    for place in (1..=entries.len()).rev() {
        let e = &entries[place - 1];
        if e.undoes.is_none() && !undone.iter().any(|u| names_place(u, place)) {
            let at = match now {
                Some(t) if t != 0.0 => t,
                _ => time_now(),
            };
            let entry = Entry {
                at,
                name: e.name.clone(),
                delta: e.delta.neg(),
                undoes: Some(Json::Int(BigInt::from_u64(place as u64))),
            };
            append(path, &entry);
            return Ok(Some(entry));
        }
    }
    Ok(None)
}

/// Each name's total, names in code-point order, totals of 0 included.
pub fn totals(entries: &[Entry]) -> BTreeMap<String, BigInt> {
    let mut out: BTreeMap<String, BigInt> = BTreeMap::new();
    for e in entries {
        let sum = match out.get(&e.name) {
            Some(t) => t.add(&e.delta),
            None => e.delta.clone(),
        };
        out.insert(e.name.clone(), sum);
    }
    out
}
