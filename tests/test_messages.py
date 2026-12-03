from bot.messages import validate_body

def test_body_checks():
    assert validate_body("") == "empty reply"
    assert validate_body("x" * 2001)
    assert validate_body("I do resale") and validate_body("it ships from my supplier")
    assert validate_body("Sizes are US sizes.") is None
