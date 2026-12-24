"""Offline counterexamples only. No TikTok traffic, URLs, user data, or publication content.
Units of time are abstract; the fixture is not a reconstruction of TikTok internals.
"""
def newly_observed(known, snapshot):
    return snapshot.keys() - known

def test_old_publication_liked_now():
    # The second column is PUBLICATION time, never time of the user's action.
    prev = {"a":100}
    nxt = {"a":100,"b":10}
    assert len([k for k,t in nxt.items() if t > max(prev.values())]) == 0
    assert newly_observed(prev.keys(), nxt) == {"b"}
    print("PASS: watermark on publication time yields 0; complete available UID-set difference yields 1.")

def test_missing_is_ambiguous():
    previous = {"a","b","c"}
    observed = {"b","c"}
    # Identical observation under two different hidden states.
    for still_liked in ({"a","b","c"}, {"b","c"}):
        assert observed <= still_liked
    assert previous - observed == {"a"}
    print("PASS: missing item has >=2 consistent explanations; no unlike/delete inferred.")

def test_relike_is_not_observable():
    previous, current = {"a"}, {"a"}
    # History 1: no change. History 2: unlike followed by new like between snapshots.
    scenario1 = previous.copy()
    scenario2 = previous.copy()
    scenario2.remove("a"); scenario2.add("a")
    assert scenario1 == scenario2 == current
    print("PASS: two ID sets alone cannot detect an intervening unlike and re-like.")
if __name__ == "__main__":
    test_old_publication_liked_now();test_missing_is_ambiguous();test_relike_is_not_observable()
