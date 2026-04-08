const revealItems = document.querySelectorAll(".reveal");

const observer = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add("is-visible");
        observer.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.18 }
);

revealItems.forEach((item) => observer.observe(item));

const financeForm = document.querySelector("#finance-form");
const chatThread = document.querySelector("#chat-thread");
const cashFlowElement = document.querySelector("#cash-flow");
const runwayElement = document.querySelector("#runway");
const debtRatioElement = document.querySelector("#debt-ratio");
const healthScoreElement = document.querySelector("#health-score");
const heroScoreElement = document.querySelector("#hero-score");
const demoButton = document.querySelector("#load-demo");

const currency = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 0,
});

function formatCurrency(value) {
  return currency.format(Number.isFinite(value) ? value : 0);
}

function clamp(value, min, max) {
  return Math.min(Math.max(value, min), max);
}

function addMessage(role, text) {
  if (!chatThread) {
    return;
  }

  const message = document.createElement("article");
  message.className = `message ${role}`;

  const label = document.createElement("p");
  label.className = "message-label";
  label.textContent = role === "user" ? "You" : "FinPilot";

  const body = document.createElement("p");
  body.textContent = text;

  message.append(label, body);
  chatThread.append(message);
  chatThread.scrollTop = chatThread.scrollHeight;
}

function buildAdvice(data) {
  const {
    income,
    expenses,
    savings,
    debt,
    debtPayment,
    goal,
    risk,
    question,
  } = data;

  const cashFlow = income - expenses - debtPayment;
  const savingsRunway = expenses > 0 ? savings / expenses : 0;
  const debtToIncome = income > 0 ? (debt / (income * 12)) * 100 : 0;
  const expenseRatio = income > 0 ? (expenses / income) * 100 : 100;

  let score = 100;
  score -= expenseRatio > 85 ? 25 : expenseRatio > 70 ? 12 : 0;
  score -= cashFlow < 0 ? 30 : cashFlow < income * 0.1 ? 12 : 0;
  score -= savingsRunway < 1 ? 25 : savingsRunway < 3 ? 12 : 0;
  score -= debtToIncome > 45 ? 18 : debtToIncome > 25 ? 8 : 0;
  score += risk === "high" && goal === "invest" && savingsRunway >= 3 ? 4 : 0;
  score = clamp(Math.round(score), 18, 98);

  const issues = [];
  const actions = [];

  if (cashFlow < 0) {
    issues.push("Your monthly plan is running negative, which means your current spending and debt payments are above your safe range.");
    actions.push("Cut or pause at least one non-essential category this month until cash flow turns positive.");
  } else if (cashFlow < income * 0.1) {
    issues.push("Your monthly surplus is small, so one surprise expense could slow your goal quickly.");
    actions.push("Protect at least 10% of income as monthly surplus before adding new investing commitments.");
  } else {
    issues.push("Your monthly cash flow is positive, which gives you room to improve savings speed or debt reduction.");
  }

  if (savingsRunway < 3) {
    issues.push("Your emergency reserve is below a comfortable level.");
    actions.push("Direct part of this month's surplus toward building a 3 to 6 month emergency fund.");
  } else if (savingsRunway >= 6) {
    issues.push("Your savings buffer is strong enough to support more deliberate goal planning.");
  }

  if (debtToIncome > 35) {
    issues.push("Debt is taking a meaningful share of your financial capacity.");
    actions.push("Use extra cash on the highest-interest debt first to reduce pressure faster.");
  }

  if (goal === "emergency") {
    actions.push("Set a fixed automatic transfer right after payday so your emergency fund grows before spending expands.");
  }

  if (goal === "debt") {
    actions.push("List your debts by interest rate and send any bonus income to the most expensive balance.");
  }

  if (goal === "home") {
    actions.push("Keep your home fund separate from daily spending so progress is visible and harder to dip into.");
  }

  if (goal === "invest") {
    if (savingsRunway < 3) {
      actions.push("Delay aggressive investing until your safety cushion is stronger.");
    } else {
      actions.push(`With a ${risk} risk profile, start with diversified funds instead of concentrated bets.`);
    }
  }

  if (goal === "retirement") {
    actions.push("Increase retirement contributions gradually, such as 1% of income every few months.");
  }

  const summary = `You asked: "${question || "How can I improve my finances?"}" Based on the numbers, your strongest priority is ${
    cashFlow < 0 ? "stabilizing monthly cash flow" :
    savingsRunway < 3 ? "strengthening your emergency buffer" :
    debtToIncome > 35 ? "reducing debt pressure" :
    "accelerating your goal with disciplined saving"
  }.`;

  const solution = `Solution plan: ${actions.slice(0, 3).join(" ")}`;
  const insight = issues.slice(0, 3).join(" ");

  return {
    cashFlow,
    savingsRunway,
    debtToIncome,
    score,
    messages: [summary, insight, solution],
  };
}

function updateDashboard(result) {
  if (!cashFlowElement || !runwayElement || !debtRatioElement || !healthScoreElement || !heroScoreElement) {
    return;
  }

  cashFlowElement.textContent = formatCurrency(result.cashFlow);
  runwayElement.textContent = `${result.savingsRunway.toFixed(1)} months`;
  debtRatioElement.textContent = `${result.debtToIncome.toFixed(1)}%`;
  healthScoreElement.textContent = `${result.score}/100`;
  heroScoreElement.textContent = String(result.score);
}

function analyzeFinances(formData) {
  const data = {
    income: Number(formData.get("income")) || 0,
    expenses: Number(formData.get("expenses")) || 0,
    savings: Number(formData.get("savings")) || 0,
    debt: Number(formData.get("debt")) || 0,
    debtPayment: Number(formData.get("debtPayment")) || 0,
    goal: formData.get("goal") || "emergency",
    risk: formData.get("risk") || "medium",
    question: formData.get("question") || "",
  };

  addMessage(
    "user",
    `Income ${formatCurrency(data.income)}, expenses ${formatCurrency(data.expenses)}, savings ${formatCurrency(data.savings)}, debt ${formatCurrency(data.debt)}.`
  );

  const result = buildAdvice(data);
  updateDashboard(result);
  result.messages.forEach((message) => addMessage("assistant", message));
}

financeForm?.addEventListener("submit", (event) => {
  event.preventDefault();
  const formData = new FormData(event.currentTarget);
  analyzeFinances(formData);
});

demoButton?.addEventListener("click", () => {
  const fields = {
    income: "4200",
    expenses: "3550",
    savings: "1200",
    debt: "18500",
    debtPayment: "650",
    goal: "debt",
    risk: "low",
    question: "I feel financially stuck. What should I change first?",
  };

  Object.entries(fields).forEach(([key, value]) => {
    const field = financeForm?.elements.namedItem(key);
    if (field) {
      field.value = value;
    }
  });

  financeForm?.requestSubmit();
});

if (financeForm) {
  financeForm.requestSubmit();
}
