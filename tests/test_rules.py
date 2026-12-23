"""The small rules every number rests on."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "pipeline"))
import ai, emails, fetch_hn


def test_only_the_brands_own_address_counts_as_real():
    assert emails.is_real("paypal.com", "PayPal")
    assert emails.is_real("mail.paypal.com", "PayPal")
    assert not emails.is_real("paypal.com.evil.net", "PayPal")
    assert not emails.is_real("notpaypal.com", "PayPal")


def test_sender_types():
    assert emails.sender_type("shop4821.onmicrosoft.com") == "Microsoft starter address"
    assert emails.sender_type("gmail.com") == "Free email address"
    assert emails.sender_type("example.org") == "Another address"


def test_brand_names_are_whole_words():
    assert emails.brands_in("PayPal Support") == ["PayPal"]
    assert emails.brands_in("Lowes Rewards") == ["Lowe's"]
    assert emails.brands_in("amazonia travel") == []


def test_words_in_job_posts():
    assert fetch_hn.has("Java", "We use Java and SQL")
    assert not fetch_hn.has("Java", "We use JavaScript")


def test_model_names_join():
    assert ai.plain("Claude Opus 4.5 (High, 32K, 20251101)") == ai.plain("claude-opus-4-5-20251101")
    assert ai.plain("GLM-5.3 (Max)") == ai.plain("zai/glm-5.3")
    assert ai.plain("Llama-3-8b") != ai.plain("Llama-3.8b")


def test_wins_out_of_100():
    assert ai.wins(1500, 1500) == 50
    assert round(ai.wins(1600, 1400), 1) == 76.0
    assert round(ai.wins(1600, 1400) + ai.wins(1400, 1600), 6) == 100
