# Octopus Energy Connector — Target Schema Spec

Target `parameter_schema` for every Octopus capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: `capability-schema-conventions.md`
- Audit findings: [`../docs/agent-permissioning/octopus.md`](../docs/agent-permissioning/octopus.md)
- Provider docs: <https://developer.octopus.energy/rest/>

## Design decisions (settled)

1. **`account_number` is the keystone allowlist root.** Every authenticated
   account capability requires it, and `octopus.list_accounts` is its source.
   Capabilities whose ID parameter depends on it check the ID is on that
   account before calling upstream.
2. **`mpan` resolver-binds to `octopus.list_electricity_meter_points`** with
   `x-enum-depends-on: [account_number]`. Same pattern for `mprn` against
   `octopus.list_gas_meter_points`.
3. **`serial_number` is per-meter, runtime input.** Operators can read it off
   the meter point payload but it is not pre-bound — meter swap-outs over time
   make pinning fragile. Documented inline.
4. **`product_code` binds to `octopus.list_products`.** Public endpoint — no
   credential dependency.
5. **`tariff_code` is operator-supplied** — depends on `product_code` *and* the
   GSP region letter. There is no `list_tariffs` capability; tariffs are
   embedded in the product payload. Documented as derived.
6. **`postcode` carries no PII redaction at schema level** but the
   permissioning doc flags it.
7. **`period_from` / `period_to` are `string` + `format: date-time`** on every
   consumption and tariff capability. Operators are urged to cap the range
   span — 30-minute granularity means a year of intraday data is ~17,500 rows
   per meter.
8. **No scope split.** Every capability declares `required_scopes: []`.
   Public product, tariff and GSP reads are separated from account data by
   capability-level deny only.

## Shared property builders

```python
def _account_number_prop():
    return {"type": "string", "description": "Octopus account number"}


def _mpan_prop():
    return {
        "type": "string",
        "description": "Electricity MPAN (13 digits)",
        "x-enum-from": "octopus.list_electricity_meter_points",
        "x-enum-from-args": {"account_number": "$param:account_number"},
        "x-enum-value-path": "$.electricity_meter_points[*].mpan",
        "x-enum-label-path": "$.electricity_meter_points[*].mpan",
        "x-enum-depends-on": ["account_number"],
    }
```

## Per-capability target schemas

### `octopus.get_account`

```python
{
    "type": "object",
    "properties": {"account_number": _account_number_prop()},
    "required": ["account_number"],
}
```

Source for the `mpan` and `mprn` resolver bindings (via the two list-*
capabilities, which are pure projections of the account payload).

---

### `octopus.list_electricity_meter_points` / `octopus.list_gas_meter_points`

Same schema as `get_account` — these capabilities exist purely as enum sources
for the runtime resolver. The adapter projects `account.properties[].{electricity,gas}_meter_points`
into a flat list and tags each entry with its `property_id`.

---

### `octopus.get_electricity_consumption`

```python
{
    "type": "object",
    "properties": {
        "account_number": _account_number_prop(),
        "mpan": _mpan_prop(),
        "serial_number": {"type": "string"},
        "period_from": {"type": "string", "format": "date-time"},
        "period_to": {"type": "string", "format": "date-time"},
        "group_by": {
            "type": "string",
            "enum": ["hour", "day", "week", "month", "quarter"],
        },
        "order_by": {"type": "string", "enum": ["period", "-period"]},
        "page_size": {"type": "integer", "minimum": 1, "maximum": 25000},
        "page": {"type": "integer", "minimum": 1},
    },
    "required": ["mpan", "serial_number"],
}
```

`account_number` is included so the runtime resolver can satisfy the
`x-enum-depends-on` on `mpan`. Same shape for `get_gas_consumption` with
`mprn` swapped in.

---

### `octopus.list_products`

```python
{
    "type": "object",
    "properties": {
        "is_variable": {"type": "boolean"},
        "is_green": {"type": "boolean"},
        "is_tracker": {"type": "boolean"},
        "is_prepay": {"type": "boolean"},
        "is_business": {"type": "boolean"},
        "available_at": {"type": "string", "format": "date-time"},
        "page": {"type": "integer", "minimum": 1},
    },
}
```

Source for the `product_code` binding.

---

### `octopus.get_product`

```python
{
    "type": "object",
    "properties": {
        "product_code": _product_code_prop(),
        "tariffs_active_at": {"type": "string", "format": "date-time"},
    },
    "required": ["product_code"],
}
```

---

### `octopus.get_electricity_standard_unit_rates` / `octopus.get_electricity_standing_charges`

```python
{
    "type": "object",
    "properties": {
        "product_code": _product_code_prop(),
        "tariff_code": {"type": "string"},
        "period_from": {"type": "string", "format": "date-time"},
        "period_to": {"type": "string", "format": "date-time"},
        "page_size": {"type": "integer", "minimum": 1, "maximum": 25000},
        "page": {"type": "integer", "minimum": 1},
    },
    "required": ["product_code", "tariff_code"],
}
```

---

### Rate variants: day / night / EV peak / EV off-peak / gas

`octopus.get_electricity_day_unit_rates`, `octopus.get_electricity_night_unit_rates`,
`octopus.get_electricity_ev_device_peak_unit_rates`,
`octopus.get_electricity_ev_device_off_peak_unit_rates`,
`octopus.get_gas_standard_unit_rates` and `octopus.get_gas_standing_charges`
share the standard-unit-rates schema above (built by `_tariff_rate_capability`).

---

### `octopus.get_electricity_meter_point`

```python
{
    "type": "object",
    "properties": {"account_number": _account_number_prop(), "mpan": _mpan_prop()},
    "required": ["mpan"],
}
```

---

### `octopus.list_grid_supply_points`

```python
{"type": "object", "properties": {"page": {"type": "integer", "minimum": 1}}}
```

---

### `octopus.get_grid_supply_point`

```python
{
    "type": "object",
    "properties": {
        "postcode": {"type": "string"},
    },
    "required": ["postcode"],
}
```

### GraphQL-backed capabilities

New GraphQL capabilities take `account_number` from `_bound_account_number_prop()`,
which resolver-binds to `octopus.list_accounts` (`$.accounts[*].number`).
`meter_id` binds to `octopus.list_electricity_meters` / `octopus.list_gas_meters`
(`$.meters[*].id`), telemetry `device_id` to `octopus.list_smart_meter_devices`
(`$.devices[*].deviceId`) and dispatch `device_id` to `octopus.list_flex_devices`
(`$.devices[*].id`), all with `x-enum-depends-on: [account_number]`.
`agreement_id` binds to `octopus.list_agreements` (`$.agreements[*].id`),
`property_id` to `octopus.list_properties` (`$.properties[*].id`),
`ledger_number` to `octopus.list_ledgers` (`$.ledgers[*].number`) and
`bill_id` on `octopus.request_printed_bill` to `octopus.list_bills` (`$.bills[*].id`).
SmartFlex mutations reuse the dispatch `device_id` binding. Every capability with
one of these account-scoped IDs lists `account_number` in `required`. Money amounts
(`amount`, `points`) are integers with `minimum: 1`; `payment_day` is 1 to 28.
Every mutation-backed capability sets `"destructive": True`.
Cursor pagination uses `first` (1-100) and `after` (the previous `next_cursor`).
Dates on billing are `format: date`; reading and telemetry windows are `format: date-time`.

## Validation checklist

- [ ] No `$param:` references to runtime-only fields.
- [ ] `mpan`, `mprn` carry `x-enum-depends-on: [account_number]`.
- [ ] All date fields carry `format: date-time` and type `string`.
- [ ] Every capability declares `required_scopes: []`.
- [ ] `serial_number` carries no enum binding (per-meter, may change).
- [ ] `pytest -x` clean.

## Known follow-ups

1. **`list_tariffs` capability** — would unlock a per-product `tariff_code`
   binding instead of relying on operator-derived codes.
2. **Date-range cap enforcement** — currently advisory in the permissioning
   doc. A schema-level `maxSpan` extension would let operators bound
   `period_to - period_from` at the resolver layer.
