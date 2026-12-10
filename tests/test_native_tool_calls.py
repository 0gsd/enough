"""Gemma's native tool-call form (0.9.2, the owner's ruling "The parser
accepts Gemma's form"): `<|tool_call>call:NAME{key:value,...}<tool_call|>`
becomes the same `ToolCall` as enough's own `<tool name="...">` form, in
parsing, in the complete-call test and in the streaming end; prose, code and
quoted examples stay text; the XML form does not change.

The samples are the ones the 0.9 eval recorded (docs/v090-landed-E1.md and
docs/v090-landed-E2.md, "For the tracker" 2 and the format misses)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from enough import council as K
from enough import tools as T

READ = "rness/paradigms/transcognition.md"

#: E2's three Gemma 4 12B samples (g40-12), as recorded. The third is written
#: twice: with the two characters `\n`, and with a real newline, since the note
#: does not say which the model sent.
E2_SAMPLES: list[tuple[str, str, dict]] = [
    ("<|tool_call>call:read_file{path:rness/paradigms/transcognition.md}<tool_call|>",
     "read_file", {"path": READ}),
    ('<|tool_call>call:read_file{path: "rness/paradigms/transcognition.md"}<tool_call|>',
     "read_file", {"path": READ}),
    ("<|tool_call>call:write_file{path:rness/active-paradigm,content:workflow-design\\n}<tool_call|>",
     "write_file", {"path": "rness/active-paradigm", "content": "workflow-design\n"}),
    ("<|tool_call>call:write_file{path:rness/active-paradigm,content:workflow-design\n}<tool_call|>",
     "write_file", {"path": "rness/active-paradigm", "content": "workflow-design\n"}),
]

#: E2's E4B format misses and E1's `<tool_call ...>`: a second family, not
#: Gemma's native form. They stay text (accepting them would be guessing).
E4B_MISSES = [
    f"<tool_call> <read_file> <path>{READ}</path> </read_file> </tool_call>",
    f'<tool_call name="read_file"> <path>{READ}</path> </tool_call>',
    f"<tool_call> <tool_name>read_file</tool_name> <path>{READ}</path> </tool_call>",
    '<tool_result name="translator">\nBonjour.\n</tool_result>',
]


def one(text: str) -> T.ToolCall:
    calls = T.parse_tool_calls(text)
    assert len(calls) == 1, calls
    return calls[0]


def fields(call: T.ToolCall) -> dict:
    out = {k: getattr(call, k) for k in ("path", "content", "command", "url") if getattr(call, k) is not None}
    out.update(call.extra)
    return out


def nothing(text: str) -> None:
    assert T.parse_tool_calls(text) == []
    assert not T.has_complete_tool_call(text)
    assert T.first_tool_call_end(text) is None


# ---------------------------------------------------------------------------
# The recorded samples
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("sample,name,args", E2_SAMPLES)
def test_each_recorded_gemma_sample_parses(sample, name, args):
    text = "I will read the paradigm first.\n" + sample
    call = one(text)
    assert (call.name, fields(call)) == (name, args)
    assert call.raw == sample
    assert call.span == (text.index("<|tool_call>"), len(text))
    assert T.has_complete_tool_call(text)
    assert T.first_tool_call_end(text) == len(text)


def test_a_native_call_is_the_same_call_as_the_xml_form():
    native = one(E2_SAMPLES[3][0])
    xml = one('<tool name="write_file">\n<path>rness/active-paradigm</path>\n'
              '<content>workflow-design\n</content>\n</tool>')
    assert (native.name, native.path, native.content, native.command, native.url, native.extra) == (
        xml.name, xml.path, xml.content, xml.command, xml.url, xml.extra)


@pytest.mark.parametrize("sample", E4B_MISSES)
def test_the_e4b_misformats_stay_text(sample):
    nothing(sample)


def test_e1s_bare_mention_is_not_a_call():
    nothing("Gemma's native `<|tool_call>call:...` form")
    nothing("<|tool_call>call:...")


# ---------------------------------------------------------------------------
# The grammar
# ---------------------------------------------------------------------------

def test_a_value_may_hold_commas_colons_and_braces():
    code = 'def f(a, b):\n    return {a: b, "k": [1, 2]}\n'
    call = one("<|tool_call>call:write_file{path:x.py,content:" + code.replace("\n", "\\n") + "}<tool_call|>")
    assert (call.path, call.content) == ("x.py", code)


def test_quoted_values_take_escapes_and_may_hold_the_separator():
    call = one(r'<|tool_call>call:write_file{path:"a b.md", content:"x,path:y\n\"q\"\\z"}<tool_call|>')
    assert (call.path, call.content) == ("a b.md", 'x,path:y\n"q"\\z')


def test_gemmas_own_string_quote_is_read_verbatim():
    call = one('<|tool_call>call:write_file{path:<|"|>p.md<|"|>,content:<|"|>a,path:b \\n}<|"|>}<tool_call|>')
    assert (call.path, call.content) == ("p.md", "a,path:b \\n}")


def test_an_unknown_backslash_stays_as_written():
    assert one(r"<|tool_call>call:shell{command:grep -E '\d+' f}<tool_call|>").command == r"grep -E '\d+' f"


def test_named_ambiguity_an_unquoted_backslash_n_is_always_a_newline():
    # Code holding the two characters \n in a string cannot be told from the
    # model's escaped newline in the unquoted form: it is read as a newline.
    call = one(r'<|tool_call>call:write_file{path:a.py,content:print("x\ny")}<tool_call|>')
    assert call.content == 'print("x\ny")'


def test_other_parameters_land_in_extra_and_tools_without_arguments_parse():
    call = one("<|tool_call>call:navigate_to_highlight{path:a.md,color:green,index:2}<tool_call|>")
    assert (call.path, call.extra) == ("a.md", {"color": "green", "index": "2"})
    call = one("<|tool_call>call:show_intro{}<tool_call|>")
    assert (call.name, fields(call)) == ("show_intro", {})
    assert one("<|tool_call>call:fetch_url{url: https://example.org/a?b=c }<tool_call|>").url == \
        "https://example.org/a?b=c"


@pytest.mark.parametrize("text", [
    # Ambiguous: an unquoted value holding "," + one of the tool's parameter names + ":".
    "<|tool_call>call:write_file{path:a.md,content:x = 1,path:b}<tool_call|>",
    "<|tool_call>call:write_file{content:see,path:a.md,path:b.md}<tool_call|>",
    "<|tool_call>call:write_file{path:a.md,content:one, content: two}<tool_call|>",
    # A key given twice, a key the tool does not take, a tool that is not one.
    "<|tool_call>call:read_file{path:a,path:b}<tool_call|>",
    "<|tool_call>call:read_file{path:a,mode:fast}<tool_call|>",
    "<|tool_call>call:read_file{file:a}<tool_call|>",
    "<|tool_call>call:translator{text:hello}<tool_call|>",
    "<|tool_call>call:scaffolder{path:a}<tool_call|>",
    # A tool whose parameters are open is left out of the native form.
    "<|tool_call>call:update_node{path:g.md,id:n1,label:x}<tool_call|>",
    # Broken quotes, junk after a quote, an empty value, a trailing comma.
    '<|tool_call>call:read_file{path:"a.md}<tool_call|>',
    '<|tool_call>call:read_file{path:"a.md" b}<tool_call|>',
    '<|tool_call>call:read_file{path:<|"|>a.md}<tool_call|>',
    "<|tool_call>call:read_file{path:}<tool_call|>",
    "<|tool_call>call:read_file{path:a.md,}<tool_call|>",
    # Not one call: two in one block, no braces, no `call:`, text around it.
    "<|tool_call>call:read_file{path:a}call:read_file{path:b}<tool_call|>",
    "<|tool_call>call:read_file{path:a}<|tool_call>call:read_file{path:b}<tool_call|>",
    "<|tool_call>call:read_file path:a<tool_call|>",
    "<|tool_call>read_file{path:a}<tool_call|>",
    "<|tool_call>I would call:read_file{path:a}<tool_call|>",
    "<|tool_call>call:read_file{path:a} and more<tool_call|>",
    # 0.9.3: the `tool:` prefix only before a native tool's name, written exactly so; the 12B's other "tool" forms
    # (docs/v092-landed-E.md, section 3) stay text.
    "<|tool_call>call:tool:translator{text:hello}<tool_call|>",
    "<|tool_call>call:tool:update_node{path:g.md,id:n1,label:x}<tool_call|>",
    "<|tool_call>call:tool:tool:shell{command:date}<tool_call|>",
    "<|tool_call>call:tools:shell{command:date}<tool_call|>",
    "<|tool_call>call:tool: shell{command:date}<tool_call|>",
    "<|tool_call>call:TOOL:shell{command:date}<tool_call|>",
    "<|tool_call>call:tool_name:shell\n<command>ls -R</command>\n</tool><tool_call|>",
    '<|tool_call>call:tool{name: "shell",command: "ls -R"}<tool_call|>',
    "<|tool_call>call:tool:read_file{path:a}call:tool:read_file{path:b}<tool_call|>",
    "<|tool_call>call:tool:read_file{path:a}call:read_file{path:b}<tool_call|>",
])
def test_what_does_not_follow_the_grammar_stays_text(text):
    nothing(text)


#: The 0.9.2 model run's one `tool:`-prefixed call (12B at 32k, chat `wd-new-paradigm` r2), as recorded.
TOOL_PREFIXED = '<|tool_call>call:tool:shell{command: "date +%Y-%m-%d_%H-%M"}<tool_call|>'


def test_a_tool_prefix_before_a_native_tools_name_is_the_same_call():
    call = one(TOOL_PREFIXED)
    assert call.name == "shell" and fields(call) == {"command": "date +%Y-%m-%d_%H-%M"}
    assert call.raw == TOOL_PREFIXED and call.span == (0, len(TOOL_PREFIXED))
    assert fields(one(TOOL_PREFIXED.replace("call:tool:", "call:"))) == fields(call)
    prefixed_read = one(f"<|tool_call>call:tool:read_file{{path:{READ}}}<tool_call|>")
    assert prefixed_read.name == "read_file" and prefixed_read.path == READ
    text = f"First the time.\n{TOOL_PREFIXED}\n"
    assert T.has_complete_tool_call(text)
    assert T.first_tool_call_end(text) == text.index(TOOL_PREFIXED) + len(TOOL_PREFIXED)


# ---------------------------------------------------------------------------
# Prose, code and quoted examples
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "To read it I would call:read_file{path:a.md} and then decide.",
    "call:read_file{path:rness/paradigms/transcognition.md}",
    "\ncall:read_file{path:a.md}\n",
    "Gemma closes with <tool_call|> and opens with <|tool_call>, nothing between.",
    "```\n<|tool_call>call:read_file{path:a.md}<tool_call|>\n```",
    "Example:\n~~~text\n<|tool_call>call:read_file{path:a.md}<tool_call|>\n~~~\n",
    "Inline: `<|tool_call>call:read_file{path:a.md}<tool_call|>` is the form.",
    "> <|tool_call>call:read_file{path:a.md}<tool_call|>",
    'The model wrote "<|tool_call>call:read_file{path:a.md}<tool_call|>" twice.',
    "It wrote “<|tool_call>call:read_file{path:a.md}<tool_call|>”.",
])
def test_prose_code_and_quoted_examples_are_not_calls(text):
    nothing(text)


def test_a_call_after_a_closed_fence_is_a_call():
    text = "```\n<|tool_call>call:read_file{path:a.md}<tool_call|>\n```\nNow for real:\n" + E2_SAMPLES[0][0]
    assert one(text).path == READ


def test_a_native_example_inside_an_xml_write_is_content_not_a_call():
    text = ('<tool name="write_file">\n<path>notes.md</path>\n<content>Gemma writes '
            '<|tool_call>call:read_file{path:a.md}<tool_call|> here.</content>\n</tool>')
    call = one(text)
    assert (call.name, call.path) == ("write_file", "notes.md")
    # Streaming: the native block closes first, but it is inside an open
    # XML block, so the stream runs on to </tool>.
    cut = text.index("<tool_call|>") + len("<tool_call|>")
    assert T.first_tool_call_end(text[:cut]) is None
    assert T.first_tool_call_end(text) == len(text)


# ---------------------------------------------------------------------------
# Both forms together; the XML form is unchanged
# ---------------------------------------------------------------------------

def test_both_forms_in_one_text_come_back_in_order():
    xml = f'<tool name="read_file">\n<path>{READ}</path>\n</tool>'
    text = E2_SAMPLES[2][0] + "\nthen\n" + xml
    calls = T.parse_tool_calls(text)
    assert [c.name for c in calls] == ["write_file", "read_file"]
    assert T.first_tool_call_end(text) == len(E2_SAMPLES[2][0])
    text = xml + "\n" + E2_SAMPLES[0][0]
    assert [c.raw for c in T.parse_tool_calls(text)] == [xml, E2_SAMPLES[0][0]]
    assert T.first_tool_call_end(text) == len(xml)


def test_the_xml_form_is_unchanged():
    text = ('<tool name="write_file">\n<path> a.md </path>\n<content>  x\n</content>\n'
            '<color>green</color>\n</tool>')
    call = one(text)
    assert (call.name, call.path, call.content, call.extra, call.span) == (
        "write_file", "a.md", "  x\n", {"color": "green"}, (0, len(text)))
    # Inside a fence the XML form is still a call, as before.
    assert one("```\n" + text + "\n```").name == "write_file"
    assert one('<tool name="no_such_tool">\n</tool>').name == "no_such_tool"


# ---------------------------------------------------------------------------
# Streaming
# ---------------------------------------------------------------------------

def test_streaming_cut_at_every_character():
    sample = E2_SAMPLES[2][0]
    text = "Switching the paradigm.\n" + sample + "\nAfter the call."
    end = text.index(sample) + len(sample)
    for i in range(len(text) + 1):
        buf = text[:i]
        if i < end:
            assert not T.has_complete_tool_call(buf), i
            assert T.first_tool_call_end(buf) is None, i
            assert T.parse_tool_calls(buf) == [], i
        else:
            assert T.has_complete_tool_call(buf), i
            assert T.first_tool_call_end(buf) == end, i
    # What the server does: cut at the end, parse, run the last call.
    calls = T.parse_tool_calls(text[:end])
    assert len(calls) == 1
    assert (calls[-1].name, fields(calls[-1])) == ("write_file", E2_SAMPLES[2][2])


def test_streaming_never_says_complete_for_a_block_parse_refuses():
    text = "<|tool_call>call:read_file{path:a,path:b}<tool_call|> then <|tool_call>call:read_file{path:c}<tool_call|>"
    end = T.first_tool_call_end(text)
    assert end == len(text)
    assert [c.path for c in T.parse_tool_calls(text[:end])] == ["c"]


# ---------------------------------------------------------------------------
# The parameter table
# ---------------------------------------------------------------------------

def test_every_native_tool_exists():
    assert set(T._NATIVE_PARAMS) <= set(T._DISPATCH), set(T._NATIVE_PARAMS) - set(T._DISPATCH)


def test_the_native_table_takes_every_tag_the_prompt_shows(project: Path, monkeypatch: pytest.MonkeyPatch):
    from test_prompt_weight import every_block
    text = every_block(project, monkeypatch)
    for m in re.finditer(r'<tool name="([a-z_]+)">(.*?)</tool>', text, re.DOTALL):
        name = m.group(1)
        if name not in T._NATIVE_PARAMS:
            continue
        tags = set(re.findall(r"<([a-zA-Z_][\w-]*)>", m.group(2)))
        assert tags <= T._NATIVE_PARAMS[name], (name, tags - T._NATIVE_PARAMS[name])


from test_prompt_weight import project  # noqa: E402,F401  (the fixture)


# ---------------------------------------------------------------------------
# The council strips the native form too
# ---------------------------------------------------------------------------

def test_the_council_strips_a_native_call_but_not_an_example():
    body, n = K.strip_tool_calls("Before.\n" + E2_SAMPLES[0][0] + "\nAfter.")
    assert n == 1 and "tool_call" not in body and "Before." in body and "After." in body
    body, n = K.strip_tool_calls("Said a thing.\n<|tool_call>call:read_file{pa")
    assert n == 1 and body.strip() == "Said a thing."
    fenced = "```\n" + E2_SAMPLES[0][0] + "\n```"
    assert K.strip_tool_calls(fenced) == (fenced, 0)
