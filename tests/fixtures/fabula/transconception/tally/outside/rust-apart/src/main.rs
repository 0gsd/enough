//! tally: counts named things from the command line in an append-only ledger.
//! A cshort of tally.fabulac.cosm, written apart from the original's source.

mod args;
mod bigint;
mod json;
mod ledger;
mod pytext;
mod render;

use std::io::Write;

use crate::bigint::BigInt;
use crate::ledger::LedgerError;

/// An error the original does not catch: Python prints a traceback and its last line, and the
/// program ends with exit status 1 (C:reliance/uncaught-error). Never a panic, which exits 101.
pub fn crash(report: &str) -> ! {
    let text = format!(
        "Traceback (most recent call last):\n  File \"tally\", line 1, in <module>\n{}\n",
        report
    );
    let mut e = std::io::stderr().lock();
    let _ = e.write_all(text.as_bytes());
    let _ = e.flush();
    std::process::exit(1)
}

fn write_out(text: &str) {
    let mut o = std::io::stdout().lock();
    let _ = o.write_all(text.as_bytes());
    let _ = o.flush();
}

fn write_err(text: &str) {
    let mut e = std::io::stderr().lock();
    let _ = e.write_all(text.as_bytes());
    let _ = e.flush();
}

/// tally add NAME [N]: appends, then reads the whole ledger back and says the name's total.
fn command_add(path: &str, name: &str, n: &BigInt) -> Result<String, LedgerError> {
    let e = ledger::add(path, name, n.clone(), None)?;
    let totals = ledger::totals(&ledger::read(path)?);
    let total = match totals.get(&e.name) {
        Some(t) => t.clone(),
        None => BigInt::zero(),
    };
    Ok(format!("{}: {}\n", e.name, total.to_py_string()))
}

/// tally show [--all] [--json]: the rows with bars, the empty message, or one JSON object.
fn command_show(path: &str, all: bool, as_json: bool) -> Result<String, LedgerError> {
    let totals = ledger::totals(&ledger::read(path)?);
    if as_json {
        let parts: Vec<String> = totals
            .iter()
            .filter(|(_, v)| all || !v.is_zero())
            .map(|(k, v)| format!("{}: {}", json::json_str(k), v.to_py_string()))
            .collect();
        return Ok(format!("{{{}}}\n", parts.join(", ")));
    }
    let lines = render::rows(&totals, all);
    if lines.is_empty() {
        Ok(format!("{}\n", render::empty_message(all)))
    } else {
        Ok(format!("{}\n", lines.join("\n")))
    }
}

/// tally undo: cancels the latest add not yet undone and says what it did.
fn command_undo(path: &str) -> Result<String, LedgerError> {
    match ledger::undo(path, None)? {
        None => Ok("nothing to undo\n".to_string()),
        Some(e) => {
            let totals = ledger::totals(&ledger::read(path)?);
            let total = match totals.get(&e.name) {
                Some(t) => t.clone(),
                None => BigInt::zero(),
            };
            let cancelled = e.delta.neg();
            Ok(format!(
                "undid {} on {}; {}: {}\n",
                cancelled.to_signed_string(),
                e.name,
                e.name,
                total.to_py_string()
            ))
        }
    }
}

/// Runs the command line on argv (the words after the program's name) and returns the exit
/// status: 0, or 1 after a LedgerError; the option reader exits with 2 itself.
fn cli_main(argv: Vec<String>) -> i32 {
    let command = args::parse_tally(&argv);
    let path = ledger::ledger_path();
    let result = match command {
        args::Command::Add { name, n } => command_add(&path, &name, &n),
        args::Command::Show { all, json } => command_show(&path, all, json),
        args::Command::Undo => command_undo(&path),
    };
    match result {
        Ok(text) => {
            write_out(&text);
            0
        }
        Err(err) => {
            write_err(&format!("tally: {}\n", err));
            1
        }
    }
}

fn main() {
    let argv: Vec<String> = std::env::args_os()
        .skip(1)
        .map(|a| a.to_string_lossy().into_owned())
        .collect();
    let code = cli_main(argv);
    std::process::exit(code);
}
