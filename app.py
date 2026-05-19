from cs50 import SQL
from flask import Flask, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import apology, login_required

app = Flask(__name__)

app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

db = SQL("sqlite:///finance.db")


def tzs(value):
    """Format value as Tanzanian shillings."""
    return f"TZS {float(value):,.0f}"


app.jinja_env.filters["tzs"] = tzs


@app.after_request
def after_request(response):
    """Prevent browser caching."""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


def explain_indicator(name, value):
    """Simple AI-style explanation for investment indicators."""
    if value is None:
        return "No data is available for this indicator."

    value = float(value)

    if name == "pe_ratio":
        if value < 8:
            return "The P/E ratio is low, which may suggest the asset is cheaper compared to its earnings. This can be attractive, but you should also check profitability and risk."
        elif value <= 15:
            return "The P/E ratio is moderate, which may suggest the asset is reasonably valued compared to its earnings."
        else:
            return "The P/E ratio is high, which may suggest the asset is expensive compared to its earnings."

    if name == "pb_ratio":
        if value < 1:
            return "The P/B ratio is below 1, which may suggest the market values the company below its book value. This may be attractive, but it can also indicate risk."
        elif value <= 2:
            return "The P/B ratio is reasonable, suggesting the price is not too far from the company’s book value."
        else:
            return "The P/B ratio is high, meaning investors are paying a premium above book value."

    if name == "dividend_yield":
        if value < 2:
            return "The dividend yield is low, so this asset may not be very attractive for income-focused investors."
        elif value <= 6:
            return "The dividend yield is reasonable and may provide useful income alongside possible price growth."
        else:
            return "The dividend yield is high. This may be attractive, but check whether the dividend is sustainable."

    if name == "roe":
        if value < 10:
            return "ROE is low, suggesting the company may not be generating strong returns from shareholders’ equity."
        elif value <= 20:
            return "ROE is healthy, showing the company is using shareholders’ equity reasonably well."
        else:
            return "ROE is strong, suggesting the company is generating high returns from shareholders’ equity."

    if name == "debt_ratio":
        if value < 40:
            return "The debt ratio is low to moderate, suggesting lower balance sheet risk."
        elif value <= 70:
            return "The debt ratio is moderate. The company uses debt, but it may still be manageable depending on cash flow."
        else:
            return "The debt ratio is high. This may increase financial risk, although banks normally have higher liability ratios."

    if name == "profit_margin":
        if value < 10:
            return "The profit margin is low, meaning only a small portion of revenue becomes profit."
        elif value <= 25:
            return "The profit margin is decent, showing reasonable profitability."
        else:
            return "The profit margin is strong, suggesting the company keeps a good portion of revenue as profit."

    if name == "revenue_growth":
        if value < 0:
            return "Revenue is declining, which may be a warning sign."
        elif value <= 5:
            return "Revenue growth is slow, suggesting limited expansion."
        else:
            return "Revenue growth is positive, which may show improving business activity."

    return "This indicator helps assess valuation, profitability, income potential, or risk."


def investment_score(financial):
    """Calculate a simple investment score out of 100."""
    score = 0

    pe = financial["pe_ratio"]
    dividend_yield = financial["dividend_yield"]
    roe = financial["roe"]
    debt_ratio = financial["debt_ratio"]
    profit_margin = financial["profit_margin"]
    revenue_growth = financial["revenue_growth"]

    if pe is not None:
        if pe <= 10:
            score += 20
        elif pe <= 15:
            score += 15
        else:
            score += 8

    if dividend_yield is not None:
        if dividend_yield >= 5:
            score += 20
        elif dividend_yield >= 2:
            score += 12
        else:
            score += 5

    if roe is not None:
        if roe >= 20:
            score += 20
        elif roe >= 10:
            score += 12
        else:
            score += 5

    if debt_ratio is not None:
        if debt_ratio <= 50:
            score += 15
        elif debt_ratio <= 75:
            score += 10
        else:
            score += 5

    if profit_margin is not None:
        if profit_margin >= 25:
            score += 15
        elif profit_margin >= 10:
            score += 10
        else:
            score += 5

    if revenue_growth is not None:
        if revenue_growth >= 10:
            score += 10
        elif revenue_growth >= 0:
            score += 5

    return min(score, 100)


def score_label(score):
    if score >= 80:
        return "Strong"
    elif score >= 65:
        return "Good"
    elif score >= 50:
        return "Neutral"
    else:
        return "Risky"


@app.route("/")
@login_required
def index():
    user_id = session["user_id"]

    holdings = db.execute(
        """
        SELECT holdings.id, holdings.symbol, holdings.shares, holdings.average_buy_price,
               assets.name, assets.current_price, assets.dividend_per_share, assets.sector
        FROM holdings
        JOIN assets ON holdings.symbol = assets.symbol
        WHERE holdings.user_id = ?
        ORDER BY holdings.symbol
        """,
        user_id,
    )

    portfolio = []
    total_invested = 0
    total_value = 0
    total_dividends = 0

    for holding in holdings:
        invested = holding["shares"] * holding["average_buy_price"]
        current_value = holding["shares"] * holding["current_price"]
        gain_loss = current_value - invested
        return_percent = (gain_loss / invested * 100) if invested > 0 else 0
        expected_dividend = holding["shares"] * holding["dividend_per_share"]

        total_invested += invested
        total_value += current_value
        total_dividends += expected_dividend

        portfolio.append({
            "id": holding["id"],
            "symbol": holding["symbol"],
            "name": holding["name"],
            "sector": holding["sector"],
            "shares": holding["shares"],
            "average_buy_price": holding["average_buy_price"],
            "current_price": holding["current_price"],
            "invested": invested,
            "current_value": current_value,
            "gain_loss": gain_loss,
            "return_percent": return_percent,
            "expected_dividend": expected_dividend,
        })

    total_gain_loss = total_value - total_invested
    total_return = (total_gain_loss / total_invested * 100) if total_invested > 0 else 0

    return render_template(
        "dashboard.html",
        portfolio=portfolio,
        total_invested=total_invested,
        total_value=total_value,
        total_gain_loss=total_gain_loss,
        total_return=total_return,
        total_dividends=total_dividends,
    )


@app.route("/assets")
@login_required
def assets():
    assets = db.execute(
        """
        SELECT assets.*, financials.pe_ratio, financials.pb_ratio,
               financials.roe, financials.dividend_yield
        FROM assets
        LEFT JOIN financials ON assets.symbol = financials.symbol
        ORDER BY assets.symbol
        """
    )
    return render_template("assets.html", assets=assets)


@app.route("/analysis/<symbol>")
@login_required
def analysis(symbol):
    rows = db.execute(
        """
        SELECT assets.*, financials.*
        FROM assets
        JOIN financials ON assets.symbol = financials.symbol
        WHERE assets.symbol = ?
        """,
        symbol.upper(),
    )

    if len(rows) != 1:
        return apology("asset not found", 404)

    asset = rows[0]
    score = investment_score(asset)
    label = score_label(score)

    explanations = {
        "pe_ratio": explain_indicator("pe_ratio", asset["pe_ratio"]),
        "pb_ratio": explain_indicator("pb_ratio", asset["pb_ratio"]),
        "dividend_yield": explain_indicator("dividend_yield", asset["dividend_yield"]),
        "roe": explain_indicator("roe", asset["roe"]),
        "debt_ratio": explain_indicator("debt_ratio", asset["debt_ratio"]),
        "profit_margin": explain_indicator("profit_margin", asset["profit_margin"]),
        "revenue_growth": explain_indicator("revenue_growth", asset["revenue_growth"]),
    }

    return render_template("analysis.html", asset=asset, score=score, label=label, explanations=explanations)


@app.route("/add", methods=["GET", "POST"])
@login_required
def add_holding():
    if request.method == "POST":
        symbol = request.form.get("symbol")
        shares = request.form.get("shares")
        average_buy_price = request.form.get("average_buy_price")

        if not symbol:
            return apology("must select asset", 400)

        asset = db.execute("SELECT * FROM assets WHERE symbol = ?", symbol)

        if len(asset) != 1:
            return apology("invalid asset", 400)

        try:
            shares = float(shares)
            average_buy_price = float(average_buy_price)
        except (TypeError, ValueError):
            return apology("shares and buy price must be numbers", 400)

        if shares <= 0 or average_buy_price <= 0:
            return apology("shares and buy price must be positive", 400)

        db.execute(
            """
            INSERT INTO holdings (user_id, symbol, shares, average_buy_price)
            VALUES (?, ?, ?, ?)
            """,
            session["user_id"],
            symbol,
            shares,
            average_buy_price,
        )

        return redirect("/")

    assets = db.execute("SELECT symbol, name FROM assets ORDER BY symbol")
    return render_template("add_holding.html", assets=assets)


@app.route("/delete/<int:holding_id>", methods=["POST"])
@login_required
def delete_holding(holding_id):
    db.execute(
        "DELETE FROM holdings WHERE id = ? AND user_id = ?",
        holding_id,
        session["user_id"],
    )
    return redirect("/")


@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()

    if request.method == "POST":
        if not request.form.get("username"):
            return apology("must provide username", 403)

        if not request.form.get("password"):
            return apology("must provide password", 403)

        rows = db.execute(
            "SELECT * FROM users WHERE username = ?",
            request.form.get("username"),
        )

        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], request.form.get("password")):
            return apology("invalid username and/or password", 403)

        session["user_id"] = rows[0]["id"]
        return redirect("/")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")

        if not username:
            return apology("must provide username", 400)

        if not password:
            return apology("must provide password", 400)

        if password != confirmation:
            return apology("passwords do not match", 400)

        try:
            user_id = db.execute(
                "INSERT INTO users (username, hash) VALUES (?, ?)",
                username,
                generate_password_hash(password),
            )
        except ValueError:
            return apology("username already exists", 400)

        session["user_id"] = user_id
        return redirect("/")

    return render_template("register.html")
