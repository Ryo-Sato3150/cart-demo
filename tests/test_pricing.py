import os
"""pricing モジュールのテスト。

src/cart/pricing.py の全関数について、正常系・異常系・境界値を網羅する。

テストの書き方の規約:
    - AAA パターン（Arrange / Act / Assert）
    - 複数入力は pytest.mark.parametrize を使う
    - 異常系は pytest.raises で例外を検証
"""

import pytest

from cart.pricing import (
    Coupon,
    Item,
    apply_discount,
    calculate_subtotal,
    calculate_tax,
    calculate_total,
    shipping_fee,
)

# ---------------------------------------------------------------------------
# calculate_subtotal
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("items", "expected"),
    [
        # 正常系: りんご100円×2 + みかん80円×3 = 200 + 240
        (
            [
                Item(name="りんご", unit_price=100, quantity=2),
                Item(name="みかん", unit_price=80, quantity=3),
            ],
            440,
        ),
        # 境界値: 単価0円（無料商品）
        ([Item(name="試供品", unit_price=0, quantity=1)], 0),
        # 境界値: 数量の最小値1
        ([Item(name="本", unit_price=1500, quantity=1)], 1500),
    ],
)
def test_calculate_subtotal_正常系と境界値(items, expected):
    # Arrange（parametrize で準備済み）

    # Act
    subtotal = calculate_subtotal(items)

    # Assert
    assert subtotal == expected


@pytest.mark.parametrize(
    ("items", "message"),
    [
        ([], "商品が1つもありません"),
        ([Item(name="りんご", unit_price=-1, quantity=1)], "単価が負の値です"),
        ([Item(name="りんご", unit_price=100, quantity=0)], "数量は1以上にしてください"),
    ],
)
def test_calculate_subtotal_異常系(items, message):
    # Arrange（parametrize で準備済み）

    # Act & Assert
    with pytest.raises(ValueError, match=message):
        calculate_subtotal(items)


# ---------------------------------------------------------------------------
# apply_discount
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("subtotal", "coupon", "expected"),
    [
        (1000, None, 1000),  # クーポンなし
        (0, None, 0),  # 境界値: 小計0円
        (1000, Coupon(kind="rate", value=0), 1000),  # 境界値: 割引率0%
        (1000, Coupon(kind="rate", value=0.5), 500),  # 割引率50%
        (1000, Coupon(kind="rate", value=1), 0),  # 境界値: 割引率100%
        (999, Coupon(kind="rate", value=0.15), 849),  # 849.15 → 切り捨てで849
        (1000, Coupon(kind="amount", value=200), 800),  # 定額割引
        (1000, Coupon(kind="amount", value=1000), 0),  # 境界値: 小計と同額
        (1000, Coupon(kind="amount", value=1500), 0),  # 小計超過でも0円未満にならない
    ],
)
def test_apply_discount_正常系と境界値(subtotal, coupon, expected):
    # Arrange（parametrize で準備済み）

    # Act
    discounted = apply_discount(subtotal, coupon)

    # Assert
    assert discounted == expected


@pytest.mark.parametrize(
    ("subtotal", "coupon", "message"),
    [
        (-1, None, "小計が負の値です"),
        (1000, Coupon(kind="rate", value=-0.1), "割引率は0〜1の範囲"),
        (1000, Coupon(kind="rate", value=1.1), "割引率は0〜1の範囲"),
        (1000, Coupon(kind="percent", value=10), "不明なクーポン種別です"),
    ],
)
def test_apply_discount_異常系(subtotal, coupon, message):
    # Arrange（parametrize で準備済み）

    # Act & Assert
    with pytest.raises(ValueError, match=message):
        apply_discount(subtotal, coupon)


# ---------------------------------------------------------------------------
# calculate_tax
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("amount", "rate", "expected"),
    [
        (1000, 0.10, 100),  # 正常系
        (109, 0.10, 10),  # 10.9 → 切り捨てで10
        (9, 0.10, 0),  # 0.9 → 切り捨てで0
        (0, 0.10, 0),  # 境界値: 金額0円
        (1000, 0.08, 80),  # 軽減税率8%
        (1000, 0, 0),  # 境界値: 税率0%
    ],
)
def test_calculate_tax_切り捨てと境界値(amount, rate, expected):
    # Arrange（parametrize で準備済み）

    # Act
    tax = calculate_tax(amount, rate)

    # Assert
    assert tax == expected


def test_calculate_tax_税率は省略時10パーセント():
    # Arrange
    amount = 109

    # Act
    tax = calculate_tax(amount)

    # Assert: 10.9 → 切り捨てで10
    assert tax == 10


@pytest.mark.parametrize(
    ("amount", "rate", "message"),
    [
        (-1, 0.10, "金額が負の値です"),
        (1000, -0.01, "税率が負の値です"),
    ],
)
def test_calculate_tax_異常系(amount, rate, message):
    # Arrange（parametrize で準備済み）

    # Act & Assert
    with pytest.raises(ValueError, match=message):
        calculate_tax(amount, rate)


# ---------------------------------------------------------------------------
# shipping_fee
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("subtotal", "expected"),
    [
        (0, 500),
        (4999, 500),  # 境界値: 閾値の1円下
        (5000, 0),  # 境界値: 閾値ちょうど → 送料無料
        (5001, 0),  # 境界値: 閾値の1円上
    ],
)
def test_送料無料の境界値(subtotal, expected):
    # Arrange（parametrize で準備済み）

    # Act
    fee = shipping_fee(subtotal)

    # Assert
    assert fee == expected


@pytest.mark.parametrize(
    ("subtotal", "expected"),
    [
        (2999, 300),  # 境界値: 変更後の閾値の1円下
        (3000, 0),  # 境界値: 変更後の閾値ちょうど
    ],
)
def test_shipping_fee_閾値と送料を変更できる(subtotal, expected):
    # Arrange
    free_threshold = 3000
    fee = 300

    # Act
    actual = shipping_fee(subtotal, free_threshold=free_threshold, fee=fee)

    # Assert
    assert actual == expected


# ---------------------------------------------------------------------------
# calculate_total（割引・税・送料の組み合わせ）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("unit_price", "coupon", "expected"),
    [
        (1000, None, 1600),  # 小計1000 + 税100 + 送料500
        (1000, Coupon(kind="amount", value=200), 1380),  # 割引後800 + 税80 + 送料500
        (4999, None, 5998),  # 4999 + 税499(499.9切り捨て) + 送料500
        (5000, None, 5500),  # 5000 + 税500 + 送料無料
        # 送料は「割引前」の小計で判定: 割引後4500でも送料無料のまま
        (5000, Coupon(kind="rate", value=0.1), 4950),  # 4500 + 税450 + 送料0
    ],
)
def test_calculate_total_割引税送料の組み合わせ(unit_price, coupon, expected):
    # Arrange
    items = [Item(name="商品", unit_price=unit_price, quantity=1)]

    # Act
    total = calculate_total(items, coupon)

    # Assert
    assert total == expected


@pytest.mark.parametrize(
    ("items", "coupon"),
    [
        ([], None),  # 空カート
        ([Item(name="商品", unit_price=1000, quantity=1)], Coupon(kind="rate", value=2)),
    ],
)
def test_calculate_total_異常系(items, coupon):
    # Arrange（parametrize で準備済み）

    # Act & Assert
    with pytest.raises(ValueError):
        calculate_total(items, coupon)
