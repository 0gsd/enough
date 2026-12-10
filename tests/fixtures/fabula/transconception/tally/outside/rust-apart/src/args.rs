//! The option reader, written by hand (C:reliance/argparse-surface and the argparse entries
//! after it): Python 3.13's argparse as tally uses it, with its usage lines, its messages,
//! exit status 2 for a refused command line, help and version on standard output with exit 0,
//! shortened long options, negative numbers as values, sub-commands and "--".

use std::io::Write;

use crate::bigint::BigInt;
use crate::pytext;

pub const VERSION_TEXT: &str = "tally 0.2.0\n";

const TOP_HELP: &str = "usage: tally [-h] [--version] {add,show,undo} ...\n\
\n\
Count things from the command line.\n\
\n\
positional arguments:\n\
\x20 {add,show,undo}\n\
\x20   add            add to a count\n\
\x20   show           show every total\n\
\x20   undo           cancel the latest add\n\
\n\
options:\n\
\x20 -h, --help       show this help message and exit\n\
\x20 --version        show program's version number and exit\n";

const ADD_HELP: &str = "usage: tally add [-h] name [n]\n\
\n\
positional arguments:\n\
\x20 name\n\
\x20 n\n\
\n\
options:\n\
\x20 -h, --help  show this help message and exit\n";

const SHOW_HELP: &str = "usage: tally show [-h] [--all] [--json]\n\
\n\
options:\n\
\x20 -h, --help  show this help message and exit\n\
\x20 --all       include totals of 0\n\
\x20 --json      print the totals as one JSON object\n";

const UNDO_HELP: &str = "usage: tally undo [-h]\n\
\n\
options:\n\
\x20 -h, --help  show this help message and exit\n";

#[derive(Clone, Copy, PartialEq, Debug)]
enum Act {
    Help,
    Version,
    All,
    Json,
}

fn act_name(a: Act) -> &'static str {
    match a {
        Act::Help => "-h/--help",
        Act::Version => "--version",
        Act::All => "--all",
        Act::Json => "--json",
    }
}

/// The positional arguments: the sub-command (nargs PARSER), add's name (one) and n (zero or one).
#[derive(Clone, Copy, PartialEq, Debug)]
enum Pos {
    Command,
    Name,
    N,
}

struct Spec {
    prog: &'static str,
    usage: &'static str,
    help: &'static str,
    options: &'static [(&'static str, Act)],
    positionals: &'static [Pos],
}

static TOP: Spec = Spec {
    prog: "tally",
    usage: "usage: tally [-h] [--version] {add,show,undo} ...\n",
    help: TOP_HELP,
    options: &[("-h", Act::Help), ("--help", Act::Help), ("--version", Act::Version)],
    positionals: &[Pos::Command],
};

static ADD: Spec = Spec {
    prog: "tally add",
    usage: "usage: tally add [-h] name [n]\n",
    help: ADD_HELP,
    options: &[("-h", Act::Help), ("--help", Act::Help)],
    positionals: &[Pos::Name, Pos::N],
};

static SHOW: Spec = Spec {
    prog: "tally show",
    usage: "usage: tally show [-h] [--all] [--json]\n",
    help: SHOW_HELP,
    options: &[("-h", Act::Help), ("--help", Act::Help), ("--all", Act::All), ("--json", Act::Json)],
    positionals: &[],
};

static UNDO: Spec = Spec {
    prog: "tally undo",
    usage: "usage: tally undo [-h]\n",
    help: UNDO_HELP,
    options: &[("-h", Act::Help), ("--help", Act::Help)],
    positionals: &[],
};

/// The command line, read.
pub enum Command {
    Add { name: String, n: BigInt },
    Show { all: bool, json: bool },
    Undo,
}

struct Namespace {
    command: Option<String>,
    name: Option<String>,
    n: Option<BigInt>,
    all: bool,
    json: bool,
    unrecognized: Vec<String>,
}

struct OptMatch {
    act: Option<Act>,
    text: String,
    explicit: Option<String>,
    sep: bool,
}

/// A refused command line: the parser's usage line, then "PROG: error: MESSAGE", exit 2.
fn fail(spec: &Spec, msg: &str) -> ! {
    let text = format!("{}{}: error: {}\n", spec.usage, spec.prog, msg);
    let mut e = std::io::stderr().lock();
    let _ = e.write_all(text.as_bytes());
    let _ = e.flush();
    std::process::exit(2)
}

fn say_and_exit(text: &str) -> ! {
    let mut o = std::io::stdout().lock();
    let _ = o.write_all(text.as_bytes());
    let _ = o.flush();
    std::process::exit(0)
}

fn find_exact(spec: &Spec, s: &str) -> Option<Act> {
    for &(os, a) in spec.options {
        if os == s {
            return Some(a);
        }
    }
    None
}

fn is_digit(c: Option<char>) -> bool {
    match c {
        Some(c) => pytext::decimal_value(c).is_some(),
        None => false,
    }
}

/// Looks like a negative number: a minus, an optional point, then a digit.
fn looks_negative(arg: &str) -> bool {
    let cs: Vec<char> = arg.chars().collect();
    if cs.first() != Some(&'-') {
        return false;
    }
    if is_digit(cs.get(1).copied()) {
        return true;
    }
    cs.get(1) == Some(&'.') && is_digit(cs.get(2).copied())
}

fn option_tuples(spec: &Spec, arg: &str) -> Vec<OptMatch> {
    let mut out: Vec<OptMatch> = Vec::new();
    let chars: Vec<char> = arg.chars().collect();
    if chars.len() >= 2 && chars[0] == '-' && chars[1] == '-' {
        let (prefix, explicit, sep) = match arg.find('=') {
            Some(i) => (&arg[..i], Some(arg[i + 1..].to_string()), true),
            None => (arg, None, false),
        };
        for &(os, a) in spec.options {
            if os.starts_with(prefix) {
                out.push(OptMatch { act: Some(a), text: os.to_string(), explicit: explicit.clone(), sep });
            }
        }
    } else if chars.len() >= 2 && chars[0] == '-' {
        let short: String = chars[..2].iter().collect();
        let short_explicit: String = chars[2..].iter().collect();
        for &(os, a) in spec.options {
            if os == short {
                out.push(OptMatch { act: Some(a), text: os.to_string(), explicit: Some(short_explicit.clone()), sep: false });
            } else if os.starts_with(arg) {
                out.push(OptMatch { act: Some(a), text: os.to_string(), explicit: None, sep: false });
            }
        }
    }
    out
}

/// Whether a word is an option (Some) or a value (None), as argparse decides it.
fn parse_optional(spec: &Spec, arg: &str) -> Option<OptMatch> {
    if arg.is_empty() || !arg.starts_with('-') {
        return None;
    }
    if let Some(a) = find_exact(spec, arg) {
        return Some(OptMatch { act: Some(a), text: arg.to_string(), explicit: None, sep: false });
    }
    if arg.chars().count() == 1 {
        return None;
    }
    if let Some(eq) = arg.find('=') {
        let os = &arg[..eq];
        let ex = &arg[eq + 1..];
        if let Some(a) = find_exact(spec, os) {
            return Some(OptMatch { act: Some(a), text: os.to_string(), explicit: Some(ex.to_string()), sep: true });
        }
    }
    let tuples = option_tuples(spec, arg);
    if tuples.len() > 1 {
        let names: Vec<&str> = tuples.iter().map(|t| t.text.as_str()).collect();
        fail(spec, &format!("ambiguous option: {} could match {}", arg, names.join(", ")));
    }
    if let Some(t) = tuples.into_iter().next() {
        return Some(t);
    }
    if looks_negative(arg) {
        return None;
    }
    if arg.contains(' ') {
        return None;
    }
    Some(OptMatch { act: None, text: arg.to_string(), explicit: None, sep: false })
}

/// How many words each positional takes, from the start of the pattern ('A' a value, 'O' an
/// option, '-' the first "--"), as argparse's patterns match: PARSER '-*A[-AO]*', one '-*A-*',
/// zero or one '-*A?-*'.
fn match_seq(kinds: &[Pos], s: &[char]) -> Option<Vec<usize>> {
    let mut at = 0usize;
    let mut counts: Vec<usize> = Vec::new();
    for &k in kinds {
        let mut i = at;
        while i < s.len() && s[i] == '-' {
            i += 1;
        }
        match k {
            Pos::Command => {
                if i < s.len() && s[i] == 'A' {
                    i = s.len();
                } else {
                    return None;
                }
            }
            Pos::Name => {
                if i < s.len() && s[i] == 'A' {
                    i += 1;
                    while i < s.len() && s[i] == '-' {
                        i += 1;
                    }
                } else {
                    return None;
                }
            }
            Pos::N => {
                if i < s.len() && s[i] == 'A' {
                    i += 1;
                }
                while i < s.len() && s[i] == '-' {
                    i += 1;
                }
            }
        }
        counts.push(i - at);
        at = i;
    }
    Some(counts)
}

fn match_partial(kinds: &[Pos], s: &[char]) -> Vec<usize> {
    for i in (1..=kinds.len()).rev() {
        if let Some(c) = match_seq(&kinds[..i], s) {
            return c;
        }
    }
    Vec::new()
}

fn take_option(spec: &Spec, a: Act, ns: &mut Namespace) {
    match a {
        Act::Help => say_and_exit(spec.help),
        Act::Version => say_and_exit(VERSION_TEXT),
        Act::All => ns.all = true,
        Act::Json => ns.json = true,
    }
}

fn take_positional(spec: &Spec, pos: Pos, strs: Vec<String>, ns: &mut Namespace) {
    match pos {
        Pos::Command => {
            let name = strs.first().cloned().unwrap_or_default();
            let sub: &'static Spec = match name.as_str() {
                "add" => &ADD,
                "show" => &SHOW,
                "undo" => &UNDO,
                _ => fail(
                    spec,
                    &format!(
                        "argument command: invalid choice: {} (choose from add, show, undo)",
                        pytext::py_repr_str(&name)
                    ),
                ),
            };
            ns.command = Some(name);
            let rest: Vec<String> = strs.into_iter().skip(1).collect();
            let sub_extras = parse_known(sub, &rest, ns);
            ns.unrecognized.extend(sub_extras);
        }
        Pos::Name => {
            ns.name = Some(strs.into_iter().next().unwrap_or_default());
        }
        Pos::N => {
            if strs.is_empty() {
                ns.n = Some(BigInt::from_u64(1));
            } else {
                match pytext::int_from_text(&strs[0]) {
                    Some(v) => ns.n = Some(v),
                    None => fail(
                        spec,
                        &format!("argument n: invalid int value: {}", pytext::py_repr_str(&strs[0])),
                    ),
                }
            }
        }
    }
}

fn consume_positionals(
    spec: &Spec,
    args: &[String],
    pattern: &[char],
    start: usize,
    remaining: &mut Vec<Pos>,
    ns: &mut Namespace,
) -> usize {
    let counts = match_partial(remaining, &pattern[start..]);
    let mut idx = start;
    let n = counts.len();
    for k in 0..n {
        let pos = remaining[k];
        let count = counts[k];
        let mut strs: Vec<String> = args[idx..idx + count].to_vec();
        if pos == Pos::Command {
            if count > 0 && pattern[idx] == '-' && !strs.is_empty() {
                strs.remove(0);
            }
        } else if pattern[idx..idx + count].contains(&'-') {
            if let Some(p) = strs.iter().position(|s| s == "--") {
                strs.remove(p);
            }
        }
        idx += count;
        take_positional(spec, pos, strs, ns);
    }
    remaining.drain(..n);
    idx
}

fn consume_optional(
    spec: &Spec,
    args: &[String],
    opts: &[Option<OptMatch>],
    start: usize,
    extras: &mut Vec<String>,
    ns: &mut Namespace,
) -> usize {
    let m = match &opts[start] {
        Some(m) => m,
        None => {
            extras.push(args[start].clone());
            return start + 1;
        }
    };
    let mut act = match m.act {
        Some(a) => a,
        None => {
            extras.push(args[start].clone());
            return start + 1;
        }
    };
    let mut os = m.text.clone();
    let mut explicit = m.explicit.clone();
    let mut sep = m.sep;
    let mut taken: Vec<Act> = Vec::new();
    loop {
        match explicit.take() {
            None => {
                taken.push(act);
                break;
            }
            Some(ex) => {
                let single_dash = os.chars().nth(1) != Some('-');
                if single_dash && !ex.is_empty() {
                    if sep || ex.starts_with('-') {
                        fail(
                            spec,
                            &format!("argument {}: ignored explicit argument {}", act_name(act), pytext::py_repr_str(&ex)),
                        );
                    }
                    taken.push(act);
                    let first = ex.chars().next().unwrap_or('-');
                    let new_os = format!("-{}", first);
                    match find_exact(spec, &new_os) {
                        Some(a2) => {
                            act = a2;
                            os = new_os;
                            let rest: String = ex.chars().skip(1).collect();
                            if rest.is_empty() {
                                explicit = None;
                                sep = false;
                            } else if let Some(r) = rest.strip_prefix('=') {
                                sep = true;
                                explicit = Some(r.to_string());
                            } else {
                                sep = false;
                                explicit = Some(rest);
                            }
                        }
                        None => {
                            extras.push(format!("-{}", ex));
                            break;
                        }
                    }
                } else {
                    fail(
                        spec,
                        &format!("argument {}: ignored explicit argument {}", act_name(act), pytext::py_repr_str(&ex)),
                    );
                }
            }
        }
    }
    for a in taken {
        take_option(spec, a, ns);
    }
    start + 1
}

/// argparse's parse_known_args for one parser: the words it does not take are returned.
fn parse_known(spec: &Spec, args: &[String], ns: &mut Namespace) -> Vec<String> {
    let mut pattern: Vec<char> = Vec::with_capacity(args.len());
    let mut opts: Vec<Option<OptMatch>> = Vec::with_capacity(args.len());
    let mut seen_dashdash = false;
    for a in args {
        if seen_dashdash {
            pattern.push('A');
            opts.push(None);
        } else if a == "--" {
            pattern.push('-');
            opts.push(None);
            seen_dashdash = true;
        } else {
            match parse_optional(spec, a) {
                Some(m) => {
                    pattern.push('O');
                    opts.push(Some(m));
                }
                None => {
                    pattern.push('A');
                    opts.push(None);
                }
            }
        }
    }
    let mut remaining: Vec<Pos> = spec.positionals.to_vec();
    let mut extras: Vec<String> = Vec::new();
    let max_opt = pattern.iter().rposition(|&c| c == 'O');
    let mut start = 0usize;
    if let Some(maxo) = max_opt {
        while start <= maxo {
            let mut next = start;
            while next <= maxo && pattern[next] != 'O' {
                next += 1;
            }
            if start != next {
                let end = consume_positionals(spec, args, &pattern, start, &mut remaining, ns);
                if end > start {
                    start = end;
                    continue;
                }
                start = end;
            }
            if pattern[start] != 'O' {
                extras.extend(args[start..next].iter().cloned());
                start = next;
            }
            start = consume_optional(spec, args, &opts, start, &mut extras, ns);
        }
    }
    let stop = consume_positionals(spec, args, &pattern, start, &mut remaining, ns);
    if stop < args.len() {
        extras.extend(args[stop..].iter().cloned());
    }
    let required: Vec<&str> = remaining
        .iter()
        .filter_map(|p| match p {
            Pos::Command => Some("command"),
            Pos::Name => Some("name"),
            Pos::N => None,
        })
        .collect();
    if !required.is_empty() {
        fail(spec, &format!("the following arguments are required: {}", required.join(", ")));
    }
    extras
}

/// The program's command line (C:interface/command.tally): tally [-h] [--version]
/// {add,show,undo} ...; a refused command line ends the program with exit status 2, help
/// and --version with 0.
pub fn parse_tally(argv: &[String]) -> Command {
    let mut ns = Namespace { command: None, name: None, n: None, all: false, json: false, unrecognized: Vec::new() };
    let mut extras = parse_known(&TOP, argv, &mut ns);
    extras.append(&mut ns.unrecognized);
    if !extras.is_empty() {
        fail(&TOP, &format!("unrecognized arguments: {}", extras.join(" ")));
    }
    match ns.command.as_deref() {
        Some("add") => Command::Add {
            name: ns.name.clone().unwrap_or_default(),
            n: ns.n.clone().unwrap_or_else(|| BigInt::from_u64(1)),
        },
        Some("show") => Command::Show { all: ns.all, json: ns.json },
        _ => Command::Undo,
    }
}
