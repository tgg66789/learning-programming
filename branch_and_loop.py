"""Practice: branch (if/elif/else) + loop (for-in)

Learned from jackfrued/Python-100-Days, Day05-06:
- if/elif/else chooses one path based on a condition
- for-in repeats a block; range(1, 101) gives 1..100 (101 excluded)
- Python uses indentation (4 spaces) instead of braces for blocks
"""

def fizzbuzz(n: int) -> str:
    if n % 15 == 0:
        return "FizzBuzz"
    elif n % 3 == 0:
        return "Fizz"
    elif n % 5 == 0:
        return "Buzz"
    else:
        return str(n)

if __name__ == "__main__":
    print([fizzbuzz(i) for i in range(1, 16)])
    total = 0
    for i in range(1, 101):
        if i % 2 == 0:
            total += i
    print("1到100偶数和 =", total)
    assert total == 2550
    assert fizzbuzz(15) == "FizzBuzz"
    print("全部测试通过 ✓")
