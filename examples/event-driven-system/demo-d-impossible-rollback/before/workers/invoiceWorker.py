def build_invoice(db_cursor, account_id: str) -> dict:
    db_cursor.execute(
        "SELECT id, plan_code, legacy_billing_tier FROM accounts WHERE id = %s",
        (account_id,),
    )
    row = db_cursor.fetchone()
    return {"accountId": row[0], "plan": row[1], "tier": row[2]}
