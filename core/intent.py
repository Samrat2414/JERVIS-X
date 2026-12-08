import re


def detect_intent(command):
    if not isinstance(command, str):
        return None, ""

    command = command.lower().strip()

    fillers = [
        "jervis",
        "please",
        "can you",
        "could you",
        "would you",
        "tell me",
        "for me",
    ]

    # Extract search queries before removing fillers from the command.
    # Fillers are removed only from the beginning, never from the query.
    search_command = " ".join(command.split())

    while search_command:
        search_command = search_command.lstrip(" ,.!?")
        for filler in fillers:
            if search_command.startswith(filler) and (
                len(search_command) == len(filler)
                or search_command[len(filler)].isspace()
                or search_command[len(filler)] in ",.!?"
            ):
                search_command = search_command[len(filler):]
                break
        else:
            break

    search_command = " ".join(search_command.split())

    if search_command.startswith("search youtube for "):
        query = search_command[len("search youtube for "):].strip()
        if query:
            return "search_youtube", query

    if search_command.startswith("search google for "):
        query = search_command[len("search google for "):].strip()
        if query:
            return "search_google", query

    # Remove fillers only from command boundaries.
    cleaned = " ".join(command.split())

    while cleaned:
        cleaned = cleaned.lstrip(" ,.!?")
        for filler in fillers:
            if cleaned.startswith(filler) and (
                len(cleaned) == len(filler)
                or cleaned[len(filler)].isspace()
                or cleaned[len(filler)] in ",.!?"
            ):
                cleaned = cleaned[len(filler):]
                break
        else:
            break

    while cleaned:
        cleaned = cleaned.rstrip(" ,.!?")
        for filler in fillers:
            if cleaned.endswith(filler) and (
                len(cleaned) == len(filler)
                or cleaned[-len(filler) - 1].isspace()
                or cleaned[-len(filler) - 1] in ",.!?"
            ):
                cleaned = cleaned[:-len(filler)]
                break
        else:
            break

    cleaned = " ".join(cleaned.split())

    # Reject actions negated within the same sentence clause.
    normalized = cleaned.replace("\u2019", "'")
    normalized = (
        normalized
        .replace(";", ",")
        .replace(":", ",")
    )
    normalized = re.sub(r"\bbut\b", ",", normalized)

    action_phrases = [
        "open youtube",
        "open google",
        "open calculator",
        "open notepad",
        "increase volume",
        "volume up",
        "decrease volume",
        "volume down",
    ]

    for clause in normalized.split(",")[-1:]:
        clause_words = (
            clause
            .replace(".", " ")
            .replace("!", " ")
            .replace("?", " ")
            .split()
        )

        for phrase in action_phrases:
            action_words = phrase.split()

            for index in range(
                len(clause_words) - len(action_words) + 1
            ):
                if clause_words[
                    index:index + len(action_words)
                ] != action_words:
                    continue

                preceding_words = clause_words[:index]

                if (
                    "don't" in preceding_words
                    or "dont" in preceding_words
                    or "never" in preceding_words
                    or any(
                        preceding_words[position:position + 2]
                        == ["do", "not"]
                        for position in range(
                            len(preceding_words) - 1
                        )
                    )
                ):
                    return None, cleaned

    # Greetings
    if cleaned in [
        "hello",
        "hi",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
    ]:
        return "greeting", None

    # Time
    if cleaned in [
        "time",
        "the time",
        "current time",
        "what time is it",
        "what is the time",
    ]:
        return "time", None

    # Date
    if cleaned in [
        "date",
        "current date",
        "today date",
        "today's date",
        "what is the date",
    ]:
        return "date", None

    # System intelligence
    if cleaned in [
        "system health",
        "system health status",
        "health status",
    ]:
        return "system_health", None

    if cleaned in [
        "system info",
        "system information",
    ]:
        return "system_info", None

    # Websites / applications
    command_prefixes = (
        "",
        "but ",
        "i want you to ",
        "i want to ",
        "i need you to ",
        "please ",
        "can you ",
        "could you ",
        "would you ",
    )

    command_candidates = [cleaned]

    if "," in cleaned:
        command_candidates.append(cleaned.rsplit(",", 1)[-1].strip())

    for original_candidate in command_candidates:
        for prefix in command_prefixes:
            candidate = original_candidate

            if prefix and candidate.startswith(prefix):
                candidate = candidate[len(prefix):]

            if re.match(r"^open youtube(?:\s|$)", candidate):
                return "open_youtube", None

            if re.match(r"^open google(?:\s|$)", candidate):
                return "open_google", None

            if re.match(r"^open calculator(?:\s|$)", candidate):
                return "open_calculator", None

            if re.match(r"^open notepad(?:\s|$)", candidate):
                return "open_notepad", None

    # Volume
    volume_candidates = [cleaned]

    if "," in cleaned:
        volume_candidates.append(cleaned.rsplit(",", 1)[-1].strip())

    for original_candidate in volume_candidates:
        for prefix in command_prefixes:
            candidate = original_candidate

            if prefix and candidate.startswith(prefix):
                candidate = candidate[len(prefix):]

            if (
                re.match(r"^increase volume(?:\s|$)", candidate)
                or re.match(r"^volume up(?:\s|$)", candidate)
            ):
                return "volume_up", None

            if (
                re.match(r"^decrease volume(?:\s|$)", candidate)
                or re.match(r"^volume down(?:\s|$)", candidate)
            ):
                return "volume_down", None

    # Battery
    battery_candidates = [cleaned]

    if "," in cleaned:
        battery_candidates.append(cleaned.rsplit(",", 1)[-1].strip())

    for original_candidate in battery_candidates:
        for prefix in command_prefixes:
            candidate = original_candidate

            if prefix and candidate.startswith(prefix):
                candidate = candidate[len(prefix):]

            if candidate in ("battery", "battery status"):
                return "battery_status", None

    # Network
    wifi_candidates = [cleaned]

    if "," in cleaned:
        wifi_candidates.append(cleaned.rsplit(",", 1)[-1].strip())

    for original_candidate in wifi_candidates:
        for prefix in command_prefixes:
            candidate = original_candidate

            if prefix and candidate.startswith(prefix):
                candidate = candidate[len(prefix):]

            if candidate in ("wifi status", "wi-fi status"):
                return "wifi_status", None

    # Search
    if cleaned.startswith("search youtube for "):
        query = cleaned.replace(
            "search youtube for ",
            "",
            1,
        ).strip()

        return "search_youtube", query

    if cleaned.startswith("search google for "):
        query = cleaned.replace(
            "search google for ",
            "",
            1,
        ).strip()

        return "search_google", query

    # Unknown command
    return None, cleaned


def detect_intents(command):
    """Detect multiple independent commands without changing detect_intent."""
    if not isinstance(command, str) or not command.strip():
        return []

    single_intent, single_value = detect_intent(command)

    # Keep search queries intact, including the word "and".
    if single_intent in ("search_google", "search_youtube"):
        return [(single_intent, single_value)]

    normalized = re.sub(
        r"^\s*first\s+",
        "",
        command.strip(),
        flags=re.IGNORECASE,
    )

    normalized = re.sub(
        r"(,\s*followed\s+by\s+)open\b",
        r" and open",
        normalized,
        flags=re.IGNORECASE,
    )

    separator = (
        r"\s+\band(?:\s+then|\s+after\s+that)?\b\s+"
        r"|,\s*(?:then|next|afterwards)\s+"
        r"|\s+\bfollowed\s+by\s+"
    )

    parts = re.split(separator, normalized, flags=re.IGNORECASE)

    if len(parts) == 1:
        return [(single_intent, single_value)] if single_intent else []

    detected = []

    for part in parts:
        intent, value = detect_intent(part)

        # Reject the entire sequence if any part is not recognized.
        if intent is None:
            return []

        detected.append((intent, value))

    return detected
