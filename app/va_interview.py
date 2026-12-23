"""va_interview.py - journalist-style interview mode for Valerie.

Valerie plays the interviewer. She asks one question at a time, can ask one
follow-up, and saves a transcript when the interview ends.

Start an interview in chat:
  "interview me about <topic>"          -> generic questions on that topic
  "interview me using <path to .txt>"   -> one question per line from a file

The question file is read as data. Blank lines and lines starting with # are
skipped. Keep private question files outside the repo.

Optional config.json keys (all optional):
  "interview_dir":           folder for transcripts (default ~/Documents/Interviews)
  "interview_persona":       interviewer name (default "Valerie")
  "interviewee_name":        name shown in the transcript header (default "the interviewee")
  "interview_llm_questions": true lets the local model write questions for a topic (default off)
"""

import datetime as dt
import os
import re

DEFAULT_DIR = "~/Documents/Interviews"
DEFAULT_PERSONA = "Valerie"
DEFAULT_INTERVIEWEE = "the interviewee"

_TOPIC_RE = re.compile(r"^\s*(?:please\s+)?interview me about\s+(.+?)\s*[?.!]*\s*$", re.I)
_FILE_RE = re.compile(r"^\s*(?:please\s+)?interview me using\s+(.+?)\s*[?.!]*\s*$", re.I)

_active_session = None


class InterviewSession:
    def __init__(self, topic, questions, doc_dir=None, persona=DEFAULT_PERSONA,
                 interviewee=DEFAULT_INTERVIEWEE, on_finish=None):
        self.on_finish = on_finish  # called with the (question, answer) list when the interview ends
        self.topic = topic
        self.questions = questions
        self.current_index = 0
        self.qa_pairs = []  # list of (question, answer)
        self.doc_dir = doc_dir
        self.persona = persona
        self.interviewee = interviewee


def settings(cfg=None):
    # Interview mode is open to every user. Kept for older callers.
    return True


def is_active():
    return _active_session is not None


def reset_session():
    global _active_session
    _active_session = None


def match_start(msg):
    """Return ("topic", text), ("file", path), or None."""
    m = _FILE_RE.match(msg or "")
    if m:
        path = m.group(1).strip().strip('"').strip("'")
        return ("file", path)
    m = _TOPIC_RE.match(msg or "")
    if m:
        return ("topic", m.group(1).strip())
    return None


def load_questions_file(path):
    """Read questions from a text file, one per line. Raises ValueError if unusable."""
    full = os.path.expanduser(path or "")
    if not full or not os.path.isfile(full):
        raise ValueError(f"I can't find the question file: {path}")
    with open(full, encoding="utf-8") as f:
        lines = f.read().splitlines()
    questions = []
    for line in lines:
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        questions.append(s)
    if not questions:
        raise ValueError(f"The question file has no questions in it: {path}")
    return questions


def generate_questions(topic, cfg=None):
    # The fixed list is the default. The local model is slow on a cold start,
    # so it only writes questions when interview_llm_questions is true.
    use_llm = (cfg or {}).get("interview_llm_questions") is True
    if not use_llm:
        return _fallback_questions(topic)
    provider = (cfg or {}).get("active_provider", "ollama")
    prompt = (
        f"You are a skilled journalist preparing an interview on: '{topic}'. "
        f"Write 8 open, friendly interview questions for the interviewee. "
        f"Cover the background, the main idea, a personal story, what surprised them, "
        f"the takeaways, the challenges, and a closing question. "
        f"Return numbered questions 1 to 8, one per line."
    )
    try:
        from brain import run_agent_loop
        res = run_agent_loop(provider, prompt, cfg)
        if res and not res.startswith("__") and len(res.strip()) > 20:
            q_list = []
            for l in res.splitlines():
                cleaned = re.sub(r"^\s*\d+[\.\)]\s*", "", l).strip()
                if cleaned and len(cleaned) > 5:
                    q_list.append(cleaned)
            if len(q_list) >= 5:
                return q_list[:8]
    except Exception:
        pass
    return _fallback_questions(topic)


def _fallback_questions(topic):
    return [
        f"What is the core idea behind {topic}?",
        f"Who is the main audience for {topic}?",
        f"Can you tell me a memorable story connected to {topic}?",
        f"What surprised you most about {topic}?",
        f"What are the main takeaways you want people to get from {topic}?",
        f"How does {topic} fit into the rest of your life or work?",
        f"What was the biggest challenge around {topic}, and how did you get through it?",
        f"To wrap up, what is your final thought on {topic}?",
    ]


def _get_unique_path(base_dir, topic_slug, date_str):
    path = os.path.join(base_dir, f"INTERVIEW-{date_str}-{topic_slug}.md")
    if not os.path.exists(path):
        return path
    counter = 2
    while True:
        path = os.path.join(base_dir, f"INTERVIEW-{date_str}-{topic_slug}-{counter}.md")
        if not os.path.exists(path):
            return path
        counter += 1


def save_transcript(session):
    base_dir = os.path.expanduser(session.doc_dir or DEFAULT_DIR)
    os.makedirs(base_dir, exist_ok=True)

    date_str = dt.datetime.now().strftime("%Y-%m-%d")
    topic_slug = re.sub(r"[^a-z0-9]+", "-", session.topic.lower()).strip("-") or "topic"
    path = _get_unique_path(base_dir, topic_slug, date_str)

    lines = [
        f"{session.persona} interviews {session.interviewee}: {session.topic}",
        f"Date: {date_str}",
        "",
    ]
    for idx, (q, a) in enumerate(session.qa_pairs, 1):
        lines.append(f"Q{idx}: {q}")
        lines.append(f"A{idx}: {a}")
        lines.append("")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


def start_custom(topic, questions, cfg=None, on_finish=None):
    """Start an interview with a fixed question list (used by the setup page). Returns the first question line."""
    global _active_session
    s = _settings_from(cfg)
    _active_session = InterviewSession(topic, list(questions), doc_dir=s["doc_dir"],
                                       persona=s["persona"], interviewee=s["interviewee"],
                                       on_finish=on_finish)
    return f"{s['persona']} ({topic}): [Question 1/{len(questions)}] {questions[0]}"


def _finish(session):
    path = save_transcript(session)
    if session.on_finish:
        try:
            session.on_finish(list(session.qa_pairs))
        except Exception:
            pass
    return path


def _settings_from(cfg):
    cfg = cfg or {}
    return {
        "doc_dir": cfg.get("interview_dir") or DEFAULT_DIR,
        "persona": cfg.get("interview_persona") or DEFAULT_PERSONA,
        "interviewee": cfg.get("interviewee_name") or DEFAULT_INTERVIEWEE,
    }


def handle_message(cfg, msg):
    """Handle a chat message in interview context. Returns a reply string, or None."""
    global _active_session
    msg_str = (msg or "").strip()
    msg_lower = msg_str.lower()

    if _active_session is not None:
        if (re.search(r"\b(end|stop|quit|finish)\s+interview\b", msg_lower)
                or msg_lower in ("end", "stop")):
            path = _finish(_active_session)
            topic_saved = _active_session.topic
            _active_session = None
            return f"Interview on '{topic_saved}' ended early. Saved transcript to {path}."

        q = _active_session.questions[_active_session.current_index]
        if re.search(r"\bskip\b", msg_lower):
            _active_session.qa_pairs.append((q, "(Skipped)"))
        else:
            _active_session.qa_pairs.append((q, msg_str))
        _active_session.current_index += 1

        if _active_session.current_index >= len(_active_session.questions):
            path = _finish(_active_session)
            _active_session = None
            return f"Interview complete! Saved transcript to {path}."

        q_next = _active_session.questions[_active_session.current_index]
        q_num = _active_session.current_index + 1
        total = len(_active_session.questions)
        return f"{_active_session.persona}: [Question {q_num}/{total}] {q_next}"

    start = match_start(msg_str)
    if start is None:
        return None

    kind, value = start
    s = _settings_from(cfg)
    if kind == "file":
        try:
            questions = load_questions_file(value)
        except ValueError as e:
            return f"{e} Nothing was started."
        topic = os.path.splitext(os.path.basename(os.path.expanduser(value)))[0]
    else:
        topic = value
        questions = generate_questions(topic, cfg)

    _active_session = InterviewSession(topic, questions, doc_dir=s["doc_dir"],
                                       persona=s["persona"], interviewee=s["interviewee"])
    return f"{s['persona']} (Interview - {topic}): [Question 1/{len(questions)}] {questions[0]}"
