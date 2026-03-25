from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date, timedelta
from shaba_dairy.database import get_db
from shaba_dairy.models.milk import MilkLedger
from shaba_dairy.models.cash import CashLedger
from shaba_dairy.routes.auth import admin_only

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/daily/{entry_date}")
def daily_report(
    entry_date: date,
    db: Session = Depends(get_db),
    current_user=Depends(admin_only)
):
    milk = db.query(MilkLedger).filter(MilkLedger.date == entry_date).first()
    cash = db.query(CashLedger).filter(CashLedger.date == entry_date).first()

    if not milk and not cash:
        raise HTTPException(status_code=404, detail="No data for this date")

    milk_data = {
        "opening": milk.opening if milk else 0,
        "purchased": milk.purchased if milk else 0,
        "total_available": milk.sub_total if milk else 0,
        "total_sold": (milk.retail_sales + milk.school) if milk else 0,
        "to_yoghurt": milk.yoghurt if milk else 0,
        "losses": milk.sour_loss if milk else 0,
        "closing_balance": milk.closing if milk else 0,
    }

    cash_data = {
        "cash_brought_forward": cash.cash_bf if cash else 0,
        "sales_today": cash.daily_sales if cash else 0,
        "total_cash": cash.cash_total if cash else 0,
        "purchases_paid": cash.purchases if cash else 0,
        "expenses": cash.other_expenses if cash else 0,
        "banked": cash.banking_saved if cash else 0,
        "closing_balance": cash.balance_cf if cash else 0,
    }

    profit_estimate = (
        (cash.daily_sales if cash else 0) -
        (cash.purchases if cash else 0) -
        (cash.other_expenses if cash else 0)
    )

    return {
        "date": entry_date,
        "milk": milk_data,
        "cash": cash_data,
        "profit_estimate_ugx": round(profit_estimate, 2),
        "summary": f"Sold {milk_data['total_sold']}L of milk. "
                   f"Cash balance: {cash_data['closing_balance']:,.0f} UGX."
    }


@router.get("/weekly")
def weekly_report(
    week_start: date,
    db: Session = Depends(get_db),
    current_user=Depends(admin_only)
):
    week_end = week_start + timedelta(days=6)

    milk_rows = db.query(MilkLedger).filter(
        MilkLedger.date >= week_start,
        MilkLedger.date <= week_end
    ).order_by(MilkLedger.date).all()

    cash_rows = db.query(CashLedger).filter(
        CashLedger.date >= week_start,
        CashLedger.date <= week_end
    ).order_by(CashLedger.date).all()

    total_purchased   = sum(r.purchased for r in milk_rows)
    total_retail      = sum(r.retail_sales for r in milk_rows)
    total_school      = sum(r.school for r in milk_rows)
    total_yoghurt     = sum(r.yoghurt for r in milk_rows)
    total_losses      = sum(r.sour_loss for r in milk_rows)
    closing_stock     = milk_rows[-1].closing if milk_rows else 0

    total_sales_ugx   = sum(r.daily_sales for r in cash_rows)
    total_expenses    = sum(r.other_expenses for r in cash_rows)
    total_purchases   = sum(r.purchases for r in cash_rows)
    total_banked      = sum(r.banking_saved for r in cash_rows)
    net_cash          = total_sales_ugx - total_expenses - total_purchases

    return {
        "week": f"{week_start} to {week_end}",
        "days_recorded": len(milk_rows),
        "milk": {
            "total_purchased_L": total_purchased,
            "total_retail_sales_L": total_retail,
            "total_school_sales_L": total_school,
            "total_to_yoghurt_L": total_yoghurt,
            "total_losses_L": total_losses,
            "closing_stock_L": closing_stock,
        },
        "cash": {
            "total_sales_ugx": total_sales_ugx,
            "total_expenses_ugx": total_expenses,
            "total_purchases_ugx": total_purchases,
            "total_banked_ugx": total_banked,
            "net_cash_ugx": round(net_cash, 2),
        }
    }


@router.get("/monthly")
def monthly_report(
    year: int,
    month: int,
    db: Session = Depends(get_db),
    current_user=Depends(admin_only)
):
    from calendar import monthrange
    first_day = date(year, month, 1)
    last_day  = date(year, month, monthrange(year, month)[1])

    milk_rows = db.query(MilkLedger).filter(
        MilkLedger.date >= first_day,
        MilkLedger.date <= last_day
    ).all()

    cash_rows = db.query(CashLedger).filter(
        CashLedger.date >= first_day,
        CashLedger.date <= last_day
    ).all()

    total_purchased = sum(r.purchased for r in milk_rows)
    total_sold      = sum(r.retail_sales + r.school for r in milk_rows)
    total_yoghurt   = sum(r.yoghurt for r in milk_rows)
    total_losses    = sum(r.sour_loss for r in milk_rows)

    total_revenue   = sum(r.daily_sales for r in cash_rows)
    total_expenses  = sum(r.other_expenses for r in cash_rows)
    total_purchases = sum(r.purchases for r in cash_rows)
    net_profit      = total_revenue - total_expenses - total_purchases

    return {
        "month": f"{year}-{month:02d}",
        "days_recorded": len(milk_rows),
        "milk": {
            "total_purchased_L": total_purchased,
            "total_sold_L": total_sold,
            "total_to_yoghurt_L": total_yoghurt,
            "total_losses_L": total_losses,
        },
        "cash": {
            "total_revenue_ugx": total_revenue,
            "total_expenses_ugx": total_expenses,
            "total_purchases_ugx": total_purchases,
            "net_profit_ugx": round(net_profit, 2),
        },
        "summary": f"{len(milk_rows)} days recorded. "
                   f"Net profit: {net_profit:,.0f} UGX. "
                   f"Total milk purchased: {total_purchased}L."
    }