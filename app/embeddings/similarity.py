def cosine_similarity(left: list[float], right: list[float]) -> float:
	if not left or not right or len(left) != len(right):
		return 0.0
	dot = sum(l * r for l, r in zip(left, right))
	return dot
