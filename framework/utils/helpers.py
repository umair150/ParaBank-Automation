import random
import string


def random_number():

    return random.randint(10000, 99999)


def random_username(prefix="qa_user"):
    """Generates a fresh, unpredictable username on every call — avoids
    reusing a fixed base (e.g. a hardcoded name) that would otherwise be
    identical in structure across every test run.
    """
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
    return f"{prefix}_{suffix}"
