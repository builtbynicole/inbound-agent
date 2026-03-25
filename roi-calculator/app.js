const DEFAULTS = {
  user_inputs: {
    monthly_inbound_volume: { label: "Monthly inbound volume", value: 2000, unit: "requests / month" },
    hot_lead_share_pct: { label: "Hot lead share", value: 0.12, unit: "ratio" },
    average_contract_value_usd: { label: "Average contract value", value: 35000, unit: "USD" },
    current_hot_lead_sla_rate_pct: { label: "Current five-minute SLA rate", value: 0.07, unit: "ratio" },
    current_manual_triage_minutes: { label: "Current manual triage", value: 15, unit: "minutes / case" },
    blended_fully_loaded_hourly_cost_usd: { label: "Blended loaded hourly cost", value: 40, unit: "USD / hour" },
    annual_system_cost_usd: { label: "Annual system cost", value: 132000, unit: "USD / year" },
    one_time_implementation_cost_usd: { label: "One-time implementation cost", value: 60000, unit: "USD once" }
  },
  agent_inputs: {
    agent_average_triage_minutes: { label: "Agent average triage", value: 4, unit: "minutes / case" },
    agent_hot_lead_sla_rate_pct: { label: "Agent five-minute SLA rate", value: 0.75, unit: "ratio" }
  },
  internal_assumptions: {
    sla_realization_pct: { value: 0.20 },
    high_intent_meeting_rate_pct: { value: 0.75 },
    meeting_to_opportunity_rate_pct: { value: 0.42 },
    opportunity_to_close_rate_pct: { value: 0.22 }
  }
};

const state = JSON.parse(JSON.stringify(DEFAULTS));

function formatCurrency(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0
  }).format(value);
}

function formatPercent(value) {
  return `${(value * 100).toFixed(1)}%`;
}

function formatNumber(value) {
  return new Intl.NumberFormat("en-US", {
    maximumFractionDigits: 1
  }).format(value);
}

function compute() {
  const monthlyInbound = state.user_inputs.monthly_inbound_volume.value;
  const hotLeadShare = state.user_inputs.hot_lead_share_pct.value;
  const highIntentMeetingRate = state.internal_assumptions.high_intent_meeting_rate_pct.value;
  const slaRealization = state.internal_assumptions.sla_realization_pct.value;
  const meetingToOpportunity = state.internal_assumptions.meeting_to_opportunity_rate_pct.value;
  const opportunityToClose = state.internal_assumptions.opportunity_to_close_rate_pct.value;
  const acv = state.user_inputs.average_contract_value_usd.value;
  const currentSlaRate = state.user_inputs.current_hot_lead_sla_rate_pct.value;
  const currentTriageMinutes = state.user_inputs.current_manual_triage_minutes.value;
  const hourlyCost = state.user_inputs.blended_fully_loaded_hourly_cost_usd.value;
  const annualSystemCost = state.user_inputs.annual_system_cost_usd.value;
  const oneTimeImplementationCost = state.user_inputs.one_time_implementation_cost_usd.value;
  const agentTriageMinutes = state.agent_inputs.agent_average_triage_minutes.value;
  const agentSlaRate = state.agent_inputs.agent_hot_lead_sla_rate_pct.value;

  const monthlyHotLeads = monthlyInbound * hotLeadShare;
  const additionalHotLeadsHitSla = monthlyHotLeads * Math.max(agentSlaRate - currentSlaRate, 0);
  const monthlyExtraMeetings = additionalHotLeadsHitSla * slaRealization * highIntentMeetingRate;
  const monthlyExtraOpportunities = monthlyExtraMeetings * meetingToOpportunity;
  const monthlyExtraClosedWon = monthlyExtraOpportunities * opportunityToClose;
  const annualIncrementalPipeline = monthlyExtraOpportunities * acv * 12;
  const annualIncrementalRevenue = monthlyExtraClosedWon * acv * 12;
  const monthlyHoursSaved = monthlyInbound * Math.max(currentTriageMinutes - agentTriageMinutes, 0) / 60;
  const annualLaborSavings = monthlyHoursSaved * hourlyCost * 12;
  const annualRunCost = annualSystemCost;
  const annualTotalBenefit = annualIncrementalRevenue + annualLaborSavings;
  const firstYearCost = annualRunCost + oneTimeImplementationCost;
  const annualNetBenefit = annualTotalBenefit - annualRunCost;
  const firstYearNetBenefit = annualTotalBenefit - firstYearCost;
  const firstYearRoi = firstYearCost ? (firstYearNetBenefit / firstYearCost) * 100 : 0;
  const paybackMonths = annualNetBenefit > 0 ? firstYearCost / (annualNetBenefit / 12) : null;

  return {
    monthlyInbound,
    monthlyHotLeads,
    additionalHotLeadsHitSla,
    monthlyExtraMeetings,
    monthlyExtraOpportunities,
    monthlyExtraClosedWon,
    annualIncrementalPipeline,
    annualIncrementalRevenue,
    monthlyHoursSaved,
    annualLaborSavings,
    annualTotalBenefit,
    annualRunCost,
    firstYearCost,
    annualNetBenefit,
    firstYearNetBenefit,
    firstYearRoi,
    paybackMonths
  };
}

function renderInputs(containerId, sectionKey) {
  const container = document.getElementById(containerId);
  container.innerHTML = "";

  Object.entries(state[sectionKey]).forEach(([key, entry]) => {
    const wrapper = document.createElement("div");
    wrapper.className = "field";

    const label = document.createElement("label");
    label.htmlFor = key;
    label.textContent = `${entry.label} · ${entry.unit}`;

    const input = document.createElement("input");
    input.id = key;
    input.type = "number";
    input.step = "any";
    input.value = entry.value;
    input.addEventListener("input", () => {
      const parsed = Number(input.value);
      state[sectionKey][key].value = Number.isFinite(parsed) ? parsed : 0;
      renderOutputs();
    });

    wrapper.append(label, input);
    container.appendChild(wrapper);
  });
}

function metricCard(label, value, subtext = "") {
  const wrapper = document.createElement("div");
  wrapper.className = "metric";

  const labelEl = document.createElement("div");
  labelEl.className = "label";
  labelEl.textContent = label;

  const valueEl = document.createElement("div");
  valueEl.className = "value";
  valueEl.textContent = value;

  wrapper.append(labelEl, valueEl);

  if (subtext) {
    const subtextEl = document.createElement("div");
    subtextEl.className = "subtext";
    subtextEl.textContent = subtext;
    wrapper.appendChild(subtextEl);
  }

  return wrapper;
}

function renderOutputs() {
  const outputs = compute();
  const outputsContainer = document.getElementById("outputs");
  outputsContainer.innerHTML = "";

  const cards = [
    metricCard("Additional hot leads hit SLA monthly", formatNumber(outputs.additionalHotLeadsHitSla), "Hot leads reached in time because of the agent"),
    metricCard("Monthly hours saved", formatNumber(outputs.monthlyHoursSaved), "Labor reduction from triage compression"),
    metricCard("Annual labor savings", formatCurrency(outputs.annualLaborSavings), "Uses the blended hourly cost input"),
    metricCard("Monthly extra meetings", formatNumber(outputs.monthlyExtraMeetings), "From faster hot-lead response"),
    metricCard("Monthly extra opportunities", formatNumber(outputs.monthlyExtraOpportunities), "Meeting-to-opportunity conversion applied"),
    metricCard("Monthly extra closed-won", formatNumber(outputs.monthlyExtraClosedWon), "Opportunity-to-close conversion applied"),
    metricCard("Annual incremental pipeline", formatCurrency(outputs.annualIncrementalPipeline), "Extra opportunities x ACV"),
    metricCard("Annual incremental revenue", formatCurrency(outputs.annualIncrementalRevenue), "Extra wins x ACV"),
    metricCard("Annual total benefit", formatCurrency(outputs.annualTotalBenefit), "Revenue + labor + retention protection"),
    metricCard("Annual run cost", formatCurrency(outputs.annualRunCost), "Platform + model + maintenance"),
    metricCard("First-year cost", formatCurrency(outputs.firstYearCost), "Run cost + implementation"),
    metricCard("First-year net benefit", formatCurrency(outputs.firstYearNetBenefit), "Total benefit minus first-year cost"),
    metricCard("First-year ROI", `${outputs.firstYearRoi.toFixed(1)}%`, outputs.paybackMonths ? `Payback in ${outputs.paybackMonths.toFixed(1)} months` : "No payback")
  ];

  cards.forEach(card => outputsContainer.appendChild(card));
}

function resetDefaults() {
  Object.keys(DEFAULTS.user_inputs).forEach(key => {
    state.user_inputs[key].value = DEFAULTS.user_inputs[key].value;
  });
  Object.keys(DEFAULTS.agent_inputs).forEach(key => {
    state.agent_inputs[key].value = DEFAULTS.agent_inputs[key].value;
  });
  renderInputs("user-inputs", "user_inputs");
  renderInputs("agent-inputs", "agent_inputs");
  renderOutputs();
}

document.getElementById("reset-button").addEventListener("click", resetDefaults);
renderInputs("user-inputs", "user_inputs");
renderInputs("agent-inputs", "agent_inputs");
renderOutputs();
