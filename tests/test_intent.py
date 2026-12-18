from core.intent import detect_intent, detect_intents


def test_detect_intent_recognizes_greeting():
    assert detect_intent("Hello") == ("greeting", None)


def test_detect_intent_normalizes_open_youtube_command():
    assert detect_intent(" JERVIS, please open YouTube ") == (
        "open_youtube",
        None,
    )


def test_detect_intent_extracts_google_search_query():
    assert detect_intent("search Google for Python tutorials") == (
        "search_google",
        "python tutorials",
    )


def test_detect_intent_extracts_youtube_search_query():
    assert detect_intent("search YouTube for Python tutorials") == (
        "search_youtube",
        "python tutorials",
    )


def test_detect_intent_treats_empty_google_search_as_unknown():
    assert detect_intent("search Google for ") == (
        None,
        "search google for",
    )


def test_detect_intent_treats_empty_youtube_search_as_unknown():
    assert detect_intent("search YouTube for ") == (
        None,
        "search youtube for",
    )


def test_detect_intent_preserves_unknown_command():
    assert detect_intent("something completely unknown") == (
        None,
        "something completely unknown",
    )

def test_detect_intent_preserves_please_inside_google_search_query():
    assert detect_intent("search Google for please help me") == (
        "search_google",
        "please help me",
    )


def test_detect_intent_preserves_jervis_inside_youtube_search_query():
    assert detect_intent("search YouTube for Jervis project") == (
        "search_youtube",
        "jervis project",
    )


def test_detect_intent_removes_leading_fillers_without_changing_search_query():
    assert detect_intent("Jervis, please search Google for please help me") == (
        "search_google",
        "please help me",
    )

def test_detect_intent_recognizes_time_with_leading_fillers():
    assert detect_intent("Jervis, tell me the time") == (
        "time",
        None,
    )


def test_detect_intent_recognizes_greeting_with_trailing_filler():
    assert detect_intent("hello please") == (
        "greeting",
        None,
    )


def test_detect_intent_handles_none_input():
    assert detect_intent(None) == (None, "")


def test_detect_intent_handles_numeric_input():
    assert detect_intent(123) == (None, "")


def test_detect_intent_handles_empty_string():
    assert detect_intent("") == (None, "")


def test_detect_intent_handles_whitespace_only_input():
    assert detect_intent("   ") == (None, "")


def test_detect_intent_rejects_dont_open_youtube():
    assert detect_intent("don't open youtube") == (
        None,
        "don't open youtube",
    )


def test_detect_intent_rejects_do_not_open_google():
    assert detect_intent("do not open google") == (
        None,
        "do not open google",
    )


def test_detect_intent_rejects_dont_open_calculator():
    assert detect_intent("don't open calculator") == (
        None,
        "don't open calculator",
    )


def test_detect_intent_rejects_dont_increase_volume():
    assert detect_intent("don't increase volume") == (
        None,
        "don't increase volume",
    )


def test_detect_intent_rejects_dont_decrease_volume_with_filler():
    assert detect_intent("please don't decrease volume") == (
        None,
        "don't decrease volume",
    )


def test_detect_intent_still_recognizes_volume_up():
    assert detect_intent("volume up") == (
        "volume_up",
        None,
    )


def test_detect_intent_rejects_discussion_of_increase_volume():
    assert detect_intent("I heard someone say increase volume") == (
        None,
        "i heard someone say increase volume",
    )


def test_detect_intent_rejects_discussion_of_volume_up():
    assert detect_intent("the phrase volume up appears in my notes") == (
        None,
        "the phrase volume up appears in my notes",
    )


def test_detect_intent_rejects_volume_up_word_prefix():
    assert detect_intent("volume upstairs") == (
        None,
        "volume upstairs",
    )


def test_detect_intent_rejects_volume_update_word_prefix():
    assert detect_intent("volume update") == (
        None,
        "volume update",
    )


def test_detect_intent_recognizes_polite_increase_volume_request():
    assert detect_intent("please increase volume") == (
        "volume_up",
        None,
    )


def test_detect_intent_recognizes_polite_decrease_volume_request():
    assert detect_intent("please decrease volume") == (
        "volume_down",
        None,
    )


def test_detect_intent_preserves_negation_inside_search_query():
    assert detect_intent("search Google for don't open youtube") == (
        "search_google",
        "don't open youtube",
    )


def test_detect_intent_rejects_negation_before_action_phrase():
    assert detect_intent("I don't want to open youtube") == (
        None,
        "i don't want to open youtube",
    )

def test_detect_intent_rejects_curly_apostrophe_negation():
    assert detect_intent("don\u2019t open youtube") == (
        None,
        "don\u2019t open youtube",
    )


def test_detect_intent_allows_action_after_dont_mind():
    assert detect_intent("I don't mind, open youtube") == (
        "open_youtube",
        None,
    )


def test_detect_intent_allows_action_after_never_mind():
    assert detect_intent("never mind, open calculator") == (
        "open_calculator",
        None,
    )


def test_detect_intent_allows_action_after_do_not_mind():
    assert detect_intent("I do not mind, increase volume") == (
        "volume_up",
        None,
    )


def test_detect_intent_rejects_past_tense_action_mention():
    assert detect_intent("I watched someone open youtube yesterday") == (
        None,
        "i watched someone open youtube yesterday",
    )


def test_detect_intent_rejects_discussion_of_action_phrase():
    assert detect_intent("the phrase open youtube appears in my notes") == (
        None,
        "the phrase open youtube appears in my notes",
    )


def test_detect_intent_recognizes_natural_language_open_request():
    assert detect_intent("I want you to open youtube") == (
        "open_youtube",
        None,
    )


def test_detect_intent_recognizes_polite_open_request():
    assert detect_intent("please open youtube when you can") == (
        "open_youtube",
        None,
    )


def test_detect_intent_recognizes_google_open_request():
    assert detect_intent("I want you to open google") == (
        "open_google",
        None,
    )

def test_detect_intent_rejects_youtube_name_prefix():
    assert detect_intent("open youtubeish") == (
        None,
        "open youtubeish",
    )


def test_detect_intent_rejects_google_name_prefix():
    assert detect_intent("open googleplus") == (
        None,
        "open googleplus",
    )


def test_detect_intent_rejects_calculator_name_prefix():
    assert detect_intent("open calculatorapp") == (
        None,
        "open calculatorapp",
    )


def test_detect_intent_rejects_notepad_name_prefix():
    assert detect_intent("open notepadplus") == (
        None,
        "open notepadplus",
    )


def test_detect_intent_rejects_discussion_of_battery_status():
    assert detect_intent("I heard someone mention battery status") == (
        None,
        "i heard someone mention battery status",
    )


def test_detect_intent_rejects_battery_status_update():
    assert detect_intent("battery status update") == (
        None,
        "battery status update",
    )


def test_detect_intent_recognizes_battery_status():
    assert detect_intent("battery status") == ("battery_status", None)


def test_detect_intent_recognizes_battery():
    assert detect_intent("battery") == ("battery_status", None)


def test_detect_intent_rejects_discussion_of_wifi_status():
    assert detect_intent("the wifi status phrase is in my notes") == (
        None,
        "the wifi status phrase is in my notes",
    )


def test_detect_intent_rejects_wifi_status_update():
    assert detect_intent("wifi status update") == (
        None,
        "wifi status update",
    )


def test_detect_intent_recognizes_wifi_status():
    assert detect_intent("wifi status") == ("wifi_status", None)


def test_detect_intent_recognizes_hyphenated_wifi_status():
    assert detect_intent("wi-fi status") == ("wifi_status", None)


def test_detect_intent_rejects_discussion_of_current_time():
    assert detect_intent("I heard someone mention current time") == (
        None,
        "i heard someone mention current time",
    )


def test_detect_intent_rejects_time_management():
    assert detect_intent("time management") == (
        None,
        "time management",
    )


def test_detect_intent_rejects_discussion_of_date():
    assert detect_intent("I mentioned the date yesterday") == (
        None,
        "i mentioned the date yesterday",
    )


def test_detect_intent_rejects_date_format():
    assert detect_intent("date format") == (
        None,
        "date format",
    )


def test_detect_intent_rejects_today_date_update():
    assert detect_intent("today date update") == (
        None,
        "today date update",
    )


def test_detect_intent_recognizes_current_date():
    assert detect_intent("current date") == ("date", None)


def test_detect_intent_recognizes_today_date():
    assert detect_intent("today date") == ("date", None)


def test_detect_intent_recognizes_what_is_the_date():
    assert detect_intent("what is the date") == ("date", None)


def test_detect_intent_rejects_discussion_of_hello():
    assert detect_intent("I said hello yesterday") == (
        None,
        "i said hello yesterday",
    )


def test_detect_intent_rejects_good_morning_routine():
    assert detect_intent("good morning routine") == (
        None,
        "good morning routine",
    )


def test_detect_intent_rejects_good_afternoon_discussion():
    assert detect_intent("I mentioned good afternoon") == (
        None,
        "i mentioned good afternoon",
    )


def test_detect_intent_rejects_good_evening_discussion():
    assert detect_intent("good evening event") == (
        None,
        "good evening event",
    )


def test_detect_intent_recognizes_hi():
    assert detect_intent("hi") == ("greeting", None)


def test_detect_intent_recognizes_hey():
    assert detect_intent("hey") == ("greeting", None)


def test_detect_intent_recognizes_good_morning():
    assert detect_intent("good morning") == ("greeting", None)


def test_detect_intent_recognizes_good_evening():
    assert detect_intent("good evening") == ("greeting", None)

def test_detect_intent_rejects_discussion_of_system_health():
    assert detect_intent("I am concerned about system health") == (
        None,
        "i am concerned about system health",
    )


def test_detect_intent_rejects_system_health_update():
    assert detect_intent("system health update") == (
        None,
        "system health update",
    )


def test_detect_intent_recognizes_system_health():
    assert detect_intent("system health") == ("system_health", None)


def test_detect_intent_recognizes_system_health_status():
    assert detect_intent("system health status") == (
        "system_health",
        None,
    )


def test_detect_intent_recognizes_health_status():
    assert detect_intent("health status") == ("system_health", None)


def test_detect_intent_recognizes_system_info():
    assert detect_intent("system info") == ("system_info", None)


def test_detect_intent_recognizes_system_information():
    assert detect_intent("system information") == (
        "system_info",
        None,
    )


def test_detect_intent_rejects_system_information_update():
    assert detect_intent("system information update") == (
        None,
        "system information update",
    )

def test_detect_intent_recognizes_system_health_with_please():
    assert detect_intent("please system health") == (
        "system_health",
        None,
    )


def test_detect_intent_recognizes_system_health_with_jervis():
    assert detect_intent("jervis system health") == (
        "system_health",
        None,
    )


def test_detect_intent_recognizes_system_health_with_can_you():
    assert detect_intent("can you system health") == (
        "system_health",
        None,
    )


def test_detect_intent_recognizes_system_info_with_tell_me():
    assert detect_intent("tell me system info") == (
        "system_info",
        None,
    )


def test_detect_intent_recognizes_system_information_with_please():
    assert detect_intent("system information please") == (
        "system_info",
        None,
    )


def test_detect_intent_recognizes_system_info_with_could_you():
    assert detect_intent("could you system info") == (
        "system_info",
        None,
    )

def test_detect_intent_allows_affirmative_app_action_after_but():
    assert detect_intent("I don't want to open youtube, but open google") == (
        "open_google",
        None,
    )


def test_detect_intent_allows_affirmative_volume_action_after_but():
    assert detect_intent("don't increase volume, but decrease volume") == (
        "volume_down",
        None,
    )

def test_detect_intents_recognizes_app_and_volume_commands():
    assert detect_intents("open youtube and increase volume") == [
        ("open_youtube", None),
        ("volume_up", None),
    ]


def test_detect_intents_recognizes_google_and_volume_commands():
    assert detect_intents("open google and decrease volume") == [
        ("open_google", None),
        ("volume_down", None),
    ]


def test_detect_intents_recognizes_multiple_app_commands():
    assert detect_intents("open calculator and open notepad") == [
        ("open_calculator", None),
        ("open_notepad", None),
    ]


def test_detect_intents_returns_single_command_as_list():
    assert detect_intents("open youtube") == [
        ("open_youtube", None),
    ]


def test_detect_intents_preserves_and_inside_search_query():
    assert detect_intents("search youtube for cats and dogs") == [
        ("search_youtube", "cats and dogs"),
    ]


def test_detect_intents_rejects_sequence_with_unknown_command():
    assert detect_intents("open youtube and dance") == []


def test_detect_intents_rejects_invalid_input():
    assert detect_intents(None) == []
    assert detect_intents("   ") == []


def test_detect_intents_recognizes_and_then_separator():
    assert detect_intents("open youtube and then increase volume") == [
        ("open_youtube", None),
        ("volume_up", None),
    ]


def test_detect_intents_recognizes_three_independent_commands():
    assert detect_intents(
        "open youtube and increase volume and open calculator"
    ) == [
        ("open_youtube", None),
        ("volume_up", None),
        ("open_calculator", None),
    ]


def test_detect_intents_recognizes_comma_then_separator():
    assert detect_intents("open youtube, then increase volume") == [
        ("open_youtube", None),
        ("volume_up", None),
    ]


def test_detect_intents_recognizes_and_after_that_separator():
    assert detect_intents("open youtube and after that open calculator") == [
        ("open_youtube", None),
        ("open_calculator", None),
    ]


def test_detect_intents_recognizes_followed_by_separator():
    assert detect_intents("open youtube, followed by open calculator") == [
        ("open_youtube", None),
        ("open_calculator", None),
    ]


def test_detect_intents_recognizes_first_and_next_separators():
    assert detect_intents(
        "first open youtube, next increase volume"
    ) == [
        ("open_youtube", None),
        ("volume_up", None),
    ]


def test_detect_intents_recognizes_afterwards_separator():
    assert detect_intents(
        "open youtube, afterwards open calculator"
    ) == [
        ("open_youtube", None),
        ("open_calculator", None),
    ]


def test_detect_intents_recognizes_combined_natural_separators():
    assert detect_intents(
        "first open youtube, next increase volume, "
        "afterwards open calculator"
    ) == [
        ("open_youtube", None),
        ("volume_up", None),
        ("open_calculator", None),
    ]


def test_detect_intents_rejects_empty_first_command():
    assert detect_intents("and open youtube") == []


def test_detect_intents_rejects_empty_middle_command():
    assert detect_intents(
        "open youtube and and increase volume"
    ) == []


def test_detect_intents_rejects_empty_final_command():
    assert detect_intents("open youtube, then") == []


def test_detect_intents_rejects_negated_sequence():
    assert detect_intents(
        "don't open youtube and increase volume"
    ) == []


def test_detect_intents_rejects_repeated_separators():
    assert detect_intents(
        "open youtube, next, afterwards open calculator"
    ) == []


def test_detect_intents_preserves_and_then_inside_search_query():
    assert detect_intents(
        "search youtube for cats and then dogs"
    ) == [("search_youtube", "cats and then dogs")]


def test_detect_intents_preserves_separator_words_inside_search_query():
    assert detect_intents(
        "search google for next afterwards followed by results"
    ) == [
        ("search_google", "next afterwards followed by results")
    ]


def test_detect_intents_preserves_comma_then_inside_search_query():
    assert detect_intents(
        "search youtube for cats, then dogs"
    ) == [("search_youtube", "cats, then dogs")]


def test_detect_intent_recognizes_battery_with_polite_prefix():
    assert detect_intent("please battery status") == ("battery_status", None)


def test_detect_intent_recognizes_wifi_with_polite_prefix():
    assert detect_intent("please wifi status") == ("wifi_status", None)
