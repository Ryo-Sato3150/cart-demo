"""pricing モジュールのテスト。

正常系・異常系・境界値を全関数について網羅する。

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
        pytest.param(
            [Item(name="りんご", unit_price=100, quantity=2)],
            200,
            id="single_item",
        ),
        pytest.param(
            [
                Item(name="りんご", unit_price=100, quantity=2),
                Item(name="みかん", unit_price=80, quantity=3),
            ],
            440,  # 200 + 240
            id="multiple_items",
        ),
        pytest.param(
            [Item(name="おまけ", unit_price=0, quantity=1)],
            0,
            id="boundary_unit_price_0",
        ),
        pytest.param(
            [Item(name="本", unit_price=1500, quantity=1)],
            1500,
            id="boundary_quantity_1",
        ),
    ],
)
def test_calculate_subtotal_正常系と境界値(items, expected):
    # Arrange: items はパラメータで渡される

    # Act
    subtotal = calculate_subtotal(items)

    # Assert
    assert subtotal == expected


@pytest.mark.parametrize(
    ("items", "message"),
    [
        pytest.param([], "商品が1つもありません", id="empty_list"),
        pytest.param(
            [Item(name="不正品", unit_price=-1, quantity=1)],
            "単価が負の値です: 不正品",
            id="unit_price_minus_1",
        ),
        pytest.param(
            [Item(name="不正品", unit_price=100, quantity=0)],
            "数量は1以上にしてください: 不正品",
            id="quantity_0",
        ),
        pytest.param(
            [Item(name="不正品", unit_price=100, quantity=-1)],
            "数量は1以上にしてください: 不正品",
            id="quantity_minus_1",
        ),
        pytest.param(
            [
                Item(name="りんご", unit_price=100, quantity=1),
                Item(name="不正品", unit_price=-50, quantity=1),
            ],
            "単価が負の値です: 不正品",
            id="invalid_second_item",
        ),
    ],
)
def test_calculate_subtotal_異常系(items, message):
    # Arrange: items はパラメータで渡される

    # Act & Assert
    with pytest.raises(ValueError, match=message):
        calculate_subtotal(items)


# ---------------------------------------------------------------------------
# apply_discount
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("subtotal", "coupon", "expected"),
    [
        pytest.param(1000, None, 1000, id="no_coupon"),
        pytest.param(1000, Coupon(kind="rate", value=0.1), 900, id="rate_10pct"),
        pytest.param(999, Coupon(kind="rate", value=0.1), 899, id="rate_floor_899.1"),
        pytest.param(1000, Coupon(kind="rate", value=0), 1000, id="boundary_rate_0"),
        pytest.param(1000, Coupon(kind="rate", value=1), 0, id="boundary_rate_1"),
        pytest.param(1000, Coupon(kind="amount", value=200), 800, id="amount_200"),
        pytest.param(1000, Coupon(kind="amount", value=100.9), 900, id="amount_truncated"),
        pytest.param(1000, Coupon(kind="amount", value=1000), 0, id="boundary_amount_eq"),
        pytest.param(1000, Coupon(kind="amount", value=1001), 0, id="amount_over_clamped_0"),
        pytest.param(0, Coupon(kind="rate", value=0.5), 0, id="boundary_subtotal_0_rate"),
        pytest.param(0, Coupon(kind="amount", value=100), 0, id="boundary_subtotal_0_amount"),
    ],
)
def test_apply_discount_正常系と境界値(subtotal, coupon, expected):
    # Arrange: subtotal / coupon はパラメータで渡される

    # Act
    discounted = apply_discount(subtotal, coupon)

    # Assert
    assert discounted == expected


@pytest.mark.parametrize(
    ("subtotal", "coupon", "message"),
    [
        pytest.param(-1, None, "小計が負の値です", id="subtotal_minus_1"),
        pytest.param(
            1000,
            Coupon(kind="rate", value=-0.01),
            "割引率は0〜1の範囲で指定してください",
            id="rate_below_0",
        ),
        pytest.param(
            1000,
            Coupon(kind="rate", value=1.01),
            "割引率は0〜1の範囲で指定してください",
            id="rate_above_1",
        ),
        pytest.param(
            1000,
            Coupon(kind="percent", value=10),
            "不明なクーポン種別です: percent",
            id="unknown_kind",
        ),
    ],
)
def test_apply_discount_異常系(subtotal, coupon, message):
    # Arrange: subtotal / coupon はパラメータで渡される

    # Act & Assert
    with pytest.raises(ValueError, match=message):
        apply_discount(subtotal, coupon)


# ---------------------------------------------------------------------------
# calculate_tax
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        pytest.param(0, 0, id="boundary_amount_0"),
        pytest.param(9, 0, id="floor_0.9_to_0"),
        pytest.param(100, 10, id="exact_100"),
        pytest.param(109, 10, id="floor_10.9_to_10"),
        pytest.param(110, 11, id="exact_110"),
        pytest.param(4500, 450, id="exact_4500"),
    ],
)
def test_calculate_tax_デフォルト税率10パーセント(amount, expected):
    # Arrange: amount はパラメータで渡される

    # Act
    tax = calculate_tax(amount)

    # Assert: 端数は切り捨て
    assert tax == expected


@pytest.mark.parametrize(
    ("amount", "rate", "expected"),
    [
        pytest.param(1000, 0.08, 80, id="rate_8pct"),
        pytest.param(105, 0.08, 8, id="rate_8pct_floor_8.4"),
        pytest.param(1000, 0, 0, id="boundary_rate_0"),
    ],
)
def test_calculate_tax_税率指定(amount, rate, expected):
    # Arrange: amount / rate はパラメータで渡される

    # Act
    tax = calculate_tax(amount, rate)

    # Assert
    assert tax == expected


@pytest.mark.parametrize(
    ("amount", "rate", "message"),
    [
        pytest.param(-1, 0.10, "金額が負の値です", id="amount_minus_1"),
        pytest.param(1000, -0.01, "税率が負の値です", id="rate_below_0"),
    ],
)
def test_calculate_tax_異常系(amount, rate, message):
    # Arrange: amount / rate はパラメータで渡される

    # Act & Assert
    with pytest.raises(ValueError, match=message):
        calculate_tax(amount, rate)


# ---------------------------------------------------------------------------
# shipping_fee
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("subtotal", "expected"),
    [
        pytest.param(0, 500, id="boundary_subtotal_0"),
        pytest.param(4999, 500, id="boundary_4999_charged"),
        pytest.param(5000, 0, id="boundary_5000_free"),
        pytest.param(5001, 0, id="boundary_5001_free"),
    ],
)
def test_shipping_fee_送料無料の境界値(subtotal, expected):
    # Arrange: subtotal はパラメータで渡される

    # Act
    fee = shipping_fee(subtotal)

    # Assert
    assert fee == expected


@pytest.mark.parametrize(
    ("subtotal", "free_threshold", "fee", "expected"),
    [
        pytest.param(2999, 3000, 300, 300, id="custom_below_threshold"),
        pytest.param(3000, 3000, 300, 0, id="custom_at_threshold"),
        pytest.param(100, 0, 500, 0, id="threshold_0_always_free"),
    ],
)
def test_shipping_fee_閾値と送料を指定(subtotal, free_threshold, fee, expected):
    # Arrange: 各値はパラメータで渡される

    # Act
    result = shipping_fee(subtotal, free_threshold=free_threshold, fee=fee)

    # Assert
    assert result == expected


# ---------------------------------------------------------------------------
# calculate_total
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("items", "coupon", "expected"),
    [
        pytest.param(
            [Item(name="本", unit_price=500, quantity=2)],
            None,
            1600,  # 小計1000 + 税100 + 送料500（5000円未満）
            id="no_coupon_with_shipping",
        ),
        pytest.param(
            [Item(name="本", unit_price=500, quantity=2)],
            Coupon(kind="amount", value=200),
            1380,  # 割引後800 + 税80 + 送料500
            id="amount_coupon_with_shipping",
        ),
        pytest.param(
            [Item(name="商品", unit_price=4999, quantity=1)],
            None,
            5998,  # 4999 + 税499（499.9切り捨て） + 送料500
            id="boundary_4999_charged",
        ),
        pytest.param(
            [Item(name="商品", unit_price=5000, quantity=1)],
            None,
            5500,  # 5000 + 税500 + 送料0
            id="boundary_5000_free",
        ),
        pytest.param(
            [Item(name="商品", unit_price=5001, quantity=1)],
            None,
            5501,  # 5001 + 税500（500.1切り捨て） + 送料0
            id="boundary_5001_free",
        ),
        pytest.param(
            [Item(name="商品", unit_price=5000, quantity=1)],
            Coupon(kind="rate", value=0.1),
            4950,  # 割引後4500 + 税450 + 送料0（送料は割引前の小計5000で判定）
            id="5000_rate10pct_still_free_4950",
        ),
        pytest.param(
            [Item(name="商品", unit_price=6000, quantity=1)],
            Coupon(kind="amount", value=1500),
            4950,  # 割引後4500 + 税450 + 送料0（送料は割引前の小計6000で判定）
            id="amount_coupon_below_5000_still_free",
        ),
        pytest.param(
            [Item(name="商品", unit_price=1000, quantity=1)],
            Coupon(kind="rate", value=1),
            500,  # 割引後0 + 税0 + 送料500
            id="full_discount_only_shipping",
        ),
    ],
)
def test_calculate_total_正常系と境界値(items, coupon, expected):
    # Arrange: items / coupon はパラメータで渡される

    # Act
    total = calculate_total(items, coupon)

    # Assert
    assert total == expected


@pytest.mark.parametrize(
    ("items", "coupon", "message"),
    [
        pytest.param([], None, "商品が1つもありません", id="empty_items"),
        pytest.param(
            [Item(name="不正品", unit_price=100, quantity=0)],
            None,
            "数量は1以上にしてください: 不正品",
            id="invalid_item",
        ),
        pytest.param(
            [Item(name="本", unit_price=1000, quantity=1)],
            Coupon(kind="rate", value=1.5),
            "割引率は0〜1の範囲で指定してください",
            id="invalid_rate",
        ),
        pytest.param(
            [Item(name="本", unit_price=1000, quantity=1)],
            Coupon(kind="free", value=0),
            "不明なクーポン種別です: free",
            id="unknown_coupon_kind",
        ),
    ],
)
def test_calculate_total_異常系(items, coupon, message):
    # Arrange: items / coupon はパラメータで渡される

    # Act & Assert
    with pytest.raises(ValueError, match=message):
        calculate_total(items, coupon)
