from pulse.forecast import predict, fit_tree, estimate


def test_tree():
    tree = fit_tree([([i], i >= 10) for i in range(20)])
    assert estimate(tree, [2]) == 0 and estimate(tree, [15]) == 1
    f = predict([{"queues": [1, 2, 3, 4]}], 100, "fixed")
    assert [x["minutes"] for x in f] == [5, 15]
    assert len(f[0]["queues"]) == 4
