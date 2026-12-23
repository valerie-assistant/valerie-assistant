"""va_interview.py - developer-build author interview mode ("a private interviewer persona").

Off by default. config.json:
  "dev_author_interview": true (or inside "developer": {"author_interview": true})
"""

import datetime as dt
import os
import re

DEFAULT_DIR = "~/Documents/Author-interviews"

_START_RE = re.compile(r"^\s*(?:please\s+)?interview me about\s+(.+?)\s*[?.!]*\s*$", re.I)

_active_session = None


class InterviewSession:
    def __init__(self, topic, questions, doc_dir=None):
        self.topic = topic
        self.questions = questions
        self.current_index = 0
        self.qa_pairs = []  # list of (question, answer)
        self.doc_dir = doc_dir


def settings(cfg):
    if not cfg:
        return False
    if cfg.get("dev_author_interview") is True:
        return True
    dev = cfg.get("developer") or {}
    if dev.get("author_interview") is True or dev.get("dev_author_interview") is True:
        return True
    return False


def is_active():
    return _active_session is not None


def reset_session():
    global _active_session
    _active_session = None


def match_start(msg):
    m = _START_RE.match(msg or "")
    if m:
        return m.group(1).strip()
    return None


def generate_questions(topic, cfg=None):
    # The model is slow on a cold start and blocks the chat, so the fixed list is the default.
    # Turn on developer.author_interview_llm_questions to let the model write the questions.
    use_llm = ((cfg or {}).get("developer") or {}).get("author_interview_llm_questions") is True
    if not use_llm:
        return _fallback_questions(topic)
    provider = (cfg or {}).get("active_provider", "ollama")
    prompt = (
        f"You are the interviewer, an expert book publishing interviewer. "
        f"Generate 8 interview questions for Jeremy A. Henry about his book/topic: '{topic}'. "
        f"Cover: book idea, target audience, a behind-the-scenes writing story, main lessons, and a closing question. "
        f"Return numbered questions 1 to 8, one per line."
    )
    try:
        from brain import run_agent_loop
        res = run_agent_loop(provider, prompt, cfg)
        if res and not res.startswith("__") and len(res.strip()) > 20:
            lines = [l.strip() for l in res.splitlines() if l.strip()]
            q_list = []
            for l in lines:
                cleaned = re.sub(r"^\d+[\.\)]\s*", "", l)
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
        f"Who is the primary reader or audience for {topic}?",
        f"Can you share a memorable story or behind-the-scenes moment from working on {topic}?",
        f"What surprised you the most while putting {topic} together?",
        f"What are the main lessons or takeaways you want readers to walk away with?",
        f"How does {topic} fit into your broader work and ecosystem?",
        f"What was the biggest challenge you faced, and how did you overcome it?",
        f"To wrap things up, what is your final closing thought or call to action for anyone diving into {topic}?"
    ]


def _get_unique_path(base_dir, topic_slug, date_str):
    filename = f"INTERVIEW-{date_str}-{topic_slug}.md"
    path = os.path.join(base_dir, filename)
    if not os.path.exists(path):
        return path
    counter = 2
    while True:
        filename = f"INTERVIEW-{date_str}-{topic_slug}-{counter}.md"
        path = os.path.join(base_dir, filename)
        if not os.path.exists(path):
            return path
        counter += 1


def save_transcript(session):
    base_dir = session.doc_dir or DEFAULT_DIR
    base_dir = os.path.expanduser(base_dir)
    os.makedirs(base_dir, exist_ok=True)

    date_str = dt.datetime.now().strftime("%Y-%m-%d")
    topic_slug = re.sub(r"[^a-z0-9]+", "-", session.topic.lower()).strip("-")
    if not topic_slug:
        topic_slug = "topic"

    path = _get_unique_path(base_dir, topic_slug, date_str)

    lines = [
        f"a private interviewer persona: {session.topic}",
        f"Date: {date_str}",
        ""
    ]
    for idx, (q, a) in enumerate(session.qa_pairs, 1):
        lines.append(f"Q{idx}: {q}")
        lines.append(f"A{idx}: {a}")
        lines.append("")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


def handle_message(cfg, msg):
    """Handle message in interview context. Returns response string if handled, or None."""
    global _active_session
    if not settings(cfg):
        return None

    msg_str = (msg or "").strip()
    msg_lower = msg_str.lower()

    if _active_session is not None:
        # Check for end interview early
        if (re.search(r"\b(end|stop|quit|finish)\s+interview\b", msg_lower) or
                msg_lower in ("end interview", "stop interview", "quit interview", "end", "stop")):
            path = save_transcript(_active_session)
            topic_saved = _active_session.topic
            _active_session = None
            return f"Interview on '{topic_saved}' ended early. Saved author interview transcript to {path}."

        # Check for skip
        if re.search(r"\bskip\b", msg_lower) or msg_lower == "skip":
            q = _active_session.questions[_active_session.current_index]
            _active_session.qa_pairs.append((q, "(Skipped)"))
            _active_session.current_index += 1
        else:
            # Normal answer to current question
            q = _active_session.questions[_active_session.current_index]
            _active_session.qa_pairs.append((q, msg_str))
            _active_session.current_index += 1

        # Check if finished
        if _active_session.current_index >= len(_active_session.questions):
            path = save_transcript(_active_session)
            topic_saved = _active_session.topic
            _active_session = None
            return f"Interview complete! Saved author interview transcript to {path}."

        # Ask next question
        q_next = _active_session.questions[_active_session.current_index]
        q_num = _active_session.current_index + 1
        total = len(_active_session.questions)
        return f"the interviewer: [Question {q_num}/{total}] {q_next}"

    # Not active, check if starting new interview
    topic = match_start(msg_str)
    if topic:
        questions = generate_questions(topic, cfg)
        doc_dir = (cfg.get("developer") or {}).get("author_interview_dir") or DEFAULT_DIR
        _active_session = InterviewSession(topic, questions, doc_dir=doc_dir)
        q_first = _active_session.questions[0]
        return f"the interviewer (Author Interview - {topic}): [Question 1/{len(questions)}] {q_first}"

    return None
