import { useEffect, useMemo, useState } from "react";
import {
  Activity, ArrowUpRight, BarChart3, BatteryCharging,
  Calculator, ChartNoAxesCombined, ChevronRight, CircleDollarSign, Clock3,
  Cpu, Gauge, House, Lightbulb, LoaderCircle, Menu, RefreshCw, SlidersHorizontal,
  Waves, X,
} from "lucide-react";
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, ComposedChart,
  Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import api, { errorMessage } from "./api";

const navigation = [
  { id: "overview", label: "Overview", icon: House },
  { id: "forecast", label: "Forecasting", icon: ChartNoAxesCombined },
  { id: "math", label: "Math analysis", icon: Activity },
  { id: "models", label: "AI models", icon: Cpu },
  { id: "bill", label: "Bill calculator", icon: Calculator },
  { id: "energy", label: "Energy optimization", icon: SlidersHorizontal },
];

const number = (value, digits = 2) =>
  Number.isFinite(Number(value)) ? Number(value).toLocaleString("en-IN", { maximumFractionDigits: digits }) : "—";
const dateLabel = (value, options = {}) =>
  new Date(value).toLocaleString("en-IN", { day: "2-digit", month: "short", ...options });

function App() {
  const [page, setPage] = useState("overview");
  const [mobileNav, setMobileNav] = useState(false);
  const [busy, setBusy] = useState(true);
  const [errors, setErrors] = useState({});
  const [data, setData] = useState({});

  async function loadDashboard() {
    setBusy(true);
    const calls = [
      ["historical", () => api.get("/historical?limit=720")],
      ["forecast", () => api.get("/forecast?horizon=24")],
      ["math", () => api.get("/math")],
      ["models", () => api.get("/models")],
      ["recommendations", () => api.get("/recommendations")],
    ];
    const results = await Promise.allSettled(calls.map(([, request]) => request()));
    const nextData = {};
    const nextErrors = {};
    results.forEach((result, index) => {
      const key = calls[index][0];
      if (result.status === "fulfilled") nextData[key] = result.value.data;
      else nextErrors[key] = errorMessage(result.reason);
    });
    setData(nextData);
    setErrors(nextErrors);
    setBusy(false);
  }

  useEffect(() => { loadDashboard(); }, []);

  const currentPage = navigation.find((item) => item.id === page);
  const allChartData = useMemo(() => {
    const history = data.historical?.points || [];
    const forecast = data.forecast?.points || [];
    return [
      ...history.map((point) => ({ ...point, forecast_kwh: null })),
      ...forecast.map((point) => ({ ...point, consumption_kwh: null, forecast_kwh: point.consumption_kwh })),
    ];
  }, [data.historical, data.forecast]);
  const latest = data.historical?.points?.at(-1)?.consumption_kwh;
  const historicalMean = data.math?.statistics?.mean_kwh;
  const selectedMetrics = data.models?.selected_test;

  return (
    <div className="app-shell">
      {mobileNav && <button className="mobile-backdrop" aria-label="Close navigation" onClick={() => setMobileNav(false)} />}
      <aside className={`sidebar ${mobileNav ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><Waves size={21} /></div>
          <div><strong>EnergyPredict</strong><span>AI ENERGY INTELLIGENCE</span></div>
          <button className="icon-button mobile-close" onClick={() => setMobileNav(false)} aria-label="Close menu"><X size={18} /></button>
        </div>
        <div className="nav-caption">WORKSPACE</div>
        <nav className="nav-list" aria-label="Main navigation">
          {navigation.map(({ id, label, icon: Icon }) => (
            <button key={id} className={`nav-item ${page === id ? "active" : ""}`} onClick={() => { setPage(id); setMobileNav(false); }}>
              <Icon size={18} strokeWidth={1.9} /><span>{label}</span>{page === id && <ChevronRight className="nav-chevron" size={16} />}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="source-card"><span className="source-dot" /><div><strong>Live model workspace</strong><small>Research dataset · UCI</small></div></div>
          <div className="sidebar-foot">ENERGY INSIGHTS · V1.0</div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-title">
            <button className="icon-button mobile-menu" onClick={() => setMobileNav(true)} aria-label="Open menu"><Menu size={20} /></button>
            <div className="breadcrumbs">ENERGY MANAGEMENT <ChevronRight size={13} /> <span>{currentPage?.label}</span></div>
          </div>
          <div className="topbar-actions"><span className={`status-pill ${data.historical ? "" : "offline"}`}><span /> {data.historical ? "DATA CONNECTED" : "API OFFLINE"}</span><button className="icon-button" onClick={loadDashboard} title="Refresh data"><RefreshCw size={17} /></button></div>
        </header>
        <section className="page-content">
          {Object.keys(errors).length > 0 && (
            <div className="error-banner"><Activity size={17} /><div><strong>Some live data could not be loaded.</strong><span>{Object.entries(errors).map(([key, value]) => `${key}: ${value}`).join(" · ")}</span></div><button onClick={loadDashboard}>Retry</button></div>
          )}
          {busy ? <LoadingState /> : (
            <>
              {page === "overview" && <Overview data={data} latest={latest} mean={historicalMean} selected={selectedMetrics} chartData={allChartData} />}
              {page === "forecast" && <Forecast data={data} chartData={allChartData} />}
              {page === "math" && <MathAnalysis data={data.math} />}
              {page === "models" && <Models data={data.models} />}
              {page === "bill" && <BillCalculator averageDaily={data.recommendations?.average_daily_kwh} />}
              {page === "energy" && <EnergyOptimization recommendations={data.recommendations} averageDaily={data.recommendations?.average_daily_kwh} />}
            </>
          )}
          <footer className="page-footer"><span>Historical source: UCI Individual household electric power consumption</span><span>Forecasts are estimates, not utility billing commitments.</span></footer>
        </section>
      </main>
    </div>
  );
}

function LoadingState() {
  return <div className="loading-state"><LoaderCircle className="spinner" size={26} /><span>Loading measured data and model outputs…</span></div>;
}

function PageHeading({ eyebrow, title, description, action }) {
  return <div className="page-heading"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action}</div>;
}

function MetricCard({ label, value, unit, icon: Icon, tone = "teal", hint }) {
  return <article className="metric-card"><div className="metric-top"><span>{label}</span><div className={`metric-icon ${tone}`}><Icon size={18} /></div></div><div className="metric-value">{value}<small>{unit}</small></div><div className="metric-hint">{hint}</div></article>;
}

function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return <div className="chart-tooltip"><strong>{dateLabel(label, { hour: "2-digit", minute: "2-digit" })}</strong>{payload.filter((entry) => entry.value != null).map((entry) => <div key={entry.dataKey}><span style={{ color: entry.color }}>{entry.name}</span><b>{number(entry.value)} kWh</b></div>)}</div>;
}

function Overview({ data, latest, mean, selected, chartData }) {
  const lastDate = data.historical?.reference_date;
  const recent = data.historical?.points || [];
  const peak = recent.reduce((max, point) => Math.max(max, point.consumption_kwh), 0);
  const avg = recent.length ? recent.reduce((sum, point) => sum + point.consumption_kwh, 0) / recent.length : undefined;
  return <>
    <PageHeading eyebrow="YOUR ENERGY, AT A GLANCE" title="Overview" description="A clear view of your household energy patterns and what may come next." action={<span className="dataset-badge"><span /> UCI HISTORICAL DATA</span>} />
    <div className="reference-note"><Clock3 size={15} /> Historical data through <strong>{lastDate ? dateLabel(lastDate, { year: "numeric", hour: "2-digit" }) : "—"}</strong>. Forecast starts one hour later.</div>
    <div className="metric-grid">
      <MetricCard label="Latest hourly use" value={number(latest)} unit="kWh" icon={BatteryCharging} hint="Most recent measured hour" />
      <MetricCard label="Average hourly use" value={number(avg)} unit="kWh" icon={Gauge} tone="blue" hint="Visible 30-day history" />
      <MetricCard label="Peak hour in view" value={number(peak)} unit="kWh" icon={ArrowUpRight} tone="amber" hint="Maximum single hourly value" />
      <MetricCard label="Selected model test RMSE" value={number(selected?.rmse, 3)} unit="kWh" icon={Cpu} tone="violet" hint={data.models?.selected_model || "Model pending"} />
    </div>
    <section className="panel chart-panel"><div className="panel-heading"><div><h2>Consumption timeline</h2><p>Measured hourly kWh and the next 24 recursive predictions</p></div><div className="legend-key"><span className="legend-dot teal-dot" />Measured <span className="legend-dot blue-dot" />Forecast</div></div>
      <div className="chart-wrap chart-large"><ResponsiveContainer width="100%" height="100%"><ComposedChart data={chartData}><CartesianGrid stroke="#edf1f5" vertical={false} /><XAxis dataKey="timestamp" tickFormatter={(value) => dateLabel(value, { day: "2-digit" })} minTickGap={44} tickLine={false} axisLine={false} /><YAxis tickLine={false} axisLine={false} width={44} /><Tooltip content={<ChartTooltip />} /><Area type="monotone" dataKey="consumption_kwh" name="Measured" stroke="#12b89b" fill="#12b89b" fillOpacity={0.10} connectNulls={false} dot={false} /><Line type="monotone" dataKey="forecast_kwh" name="Forecast" stroke="#4e7df3" strokeWidth={2.2} strokeDasharray="5 4" connectNulls={false} dot={false} /></ComposedChart></ResponsiveContainer></div>
    </section>
    <div className="lower-grid">
      <section className="panel"><div className="panel-heading"><div><h2>Next 24 hours</h2><p>{data.forecast?.model || "Selected model"} · hourly recursive forecast</p></div><span className="live-tag">FORECAST</span></div>
        <div className="chart-wrap chart-medium"><ResponsiveContainer width="100%" height="100%"><AreaChart data={data.forecast?.points || []}><CartesianGrid stroke="#edf1f5" vertical={false} /><XAxis dataKey="timestamp" tickFormatter={(v) => new Date(v).toLocaleTimeString("en-IN", { hour: "2-digit" })} interval={3} tickLine={false} axisLine={false} /><YAxis tickLine={false} axisLine={false} width={40} /><Tooltip content={<ChartTooltip />} /><Area dataKey="consumption_kwh" name="Forecast" type="monotone" stroke="#4e7df3" fill="#4e7df3" fillOpacity={0.12} /></AreaChart></ResponsiveContainer></div>
      </section>
      <section className="panel recommendation-panel"><div className="panel-heading"><div><h2>Energy insights</h2><p>Grounded in the latest observed profile</p></div><div className="recommend-icon"><Lightbulb size={17} /></div></div>
        <div className="insight-stat"><span>Average daily use</span><strong>{number(data.recommendations?.average_daily_kwh)} <small>kWh/day</small></strong></div>
        <div className="insight-stat"><span>Highest average hour</span><strong>{String(data.recommendations?.highest_average_hour ?? "—").padStart(2, "0")}:00</strong></div>
        <p className="insight-copy">{data.recommendations?.recommendations?.[0]?.message || "Historical recommendations will appear when data is available."}</p>
        <div className="note-inline"><CircleDollarSign size={15} /> Cost savings depend on your actual utility tariff.</div>
      </section>
    </div>
  </>;
}

function Forecast({ data, chartData }) {
  const prediction = data.forecast;
  const points = prediction?.points || [];
  const total = points.reduce((sum, point) => sum + point.consumption_kwh, 0);
  const max = points.reduce((best, point) => point.consumption_kwh > best.consumption_kwh ? point : best, { consumption_kwh: 0 });
  return <>
    <PageHeading eyebrow="SHORT-TERM PREDICTION" title="Electricity forecasting" description="Recursive hour-ahead predictions use only historical measurements and earlier forecast steps." />
    <div className="reference-note"><Clock3 size={15} /> Reference: observed data ends <strong>{prediction?.reference_date ? dateLabel(prediction.reference_date, { year: "numeric", hour: "2-digit" }) : "—"}</strong>. Forecast is not measured data.</div>
    <div className="metric-grid three">
      <MetricCard label="Forecast energy · 24h" value={number(total)} unit="kWh" icon={BatteryCharging} hint="Sum of the next 24 hourly predictions" />
      <MetricCard label="Highest forecast hour" value={number(max.consumption_kwh)} unit="kWh" icon={ArrowUpRight} tone="amber" hint={max.timestamp ? dateLabel(max.timestamp, { hour: "2-digit" }) : "No forecast available"} />
      <MetricCard label="Forecasting model" value={prediction?.model || "—"} unit="" icon={Cpu} tone="blue" hint="Selected using validation RMSE" />
    </div>
    <section className="panel chart-panel"><div className="panel-heading"><div><h2>Historical context & forecast</h2><p>Dashed line marks the recursively generated forecast horizon.</p></div><span className="dataset-badge"><span /> MEASURED + PREDICTED</span></div>
      <div className="chart-wrap chart-large"><ResponsiveContainer width="100%" height="100%"><ComposedChart data={chartData}><CartesianGrid stroke="#edf1f5" vertical={false} /><XAxis dataKey="timestamp" tickFormatter={(v) => dateLabel(v, { hour: "2-digit" })} minTickGap={55} tickLine={false} axisLine={false} /><YAxis tickLine={false} axisLine={false} width={44} /><Tooltip content={<ChartTooltip />} /><ReferenceLine x={prediction?.points?.[0]?.timestamp} stroke="#8998ad" strokeDasharray="4 4" /><Area dataKey="consumption_kwh" name="Measured" stroke="#12b89b" fill="#12b89b" fillOpacity={0.10} dot={false} /><Line dataKey="forecast_kwh" name="Forecast" stroke="#4e7df3" strokeWidth={2.4} strokeDasharray="5 4" dot={{ r: 2 }} /></ComposedChart></ResponsiveContainer></div>
    </section>
    <section className="panel table-panel"><div className="panel-heading"><div><h2>Hourly forecast values</h2><p>Reference time zone follows the source dataset (local, timezone-naive timestamps).</p></div></div>
      <div className="table-scroll"><table><thead><tr><th>Forecast hour</th><th>Predicted consumption</th><th>Data type</th></tr></thead><tbody>{points.map((point) => <tr key={point.timestamp}><td>{dateLabel(point.timestamp, { year: "numeric", hour: "2-digit", minute: "2-digit" })}</td><td><strong>{number(point.consumption_kwh, 4)} kWh</strong></td><td><span className="forecast-label">Model estimate</span></td></tr>)}</tbody></table></div>
    </section>
  </>;
}

function MathAnalysis({ data }) {
  const stats = data?.statistics;
  return <>
    <PageHeading eyebrow="APPLIED MATHEMATICS" title="Mathematical analysis" description="Descriptive statistics and time-series calculations computed from the measured hourly dataset." />
    <div className="metric-grid four">
      <MetricCard label="Mean" value={number(stats?.mean_kwh, 4)} unit="kWh" icon={Activity} hint="Arithmetic average per hour" />
      <MetricCard label="Median" value={number(stats?.median_kwh, 4)} unit="kWh" icon={Gauge} tone="blue" hint="50th percentile per hour" />
      <MetricCard label="Variance" value={number(stats?.variance_kwh_squared, 5)} unit="kWh²" icon={BarChart3} tone="amber" hint="Sample variance (ddof = 1)" />
      <MetricCard label="Std. deviation" value={number(stats?.standard_deviation_kwh, 4)} unit="kWh" icon={Waves} tone="violet" hint="Sample standard deviation" />
    </div>
    <div className="analysis-grid">
      <section className="panel"><div className="panel-heading"><div><h2>Seven-day moving average</h2><p>Daily energy, smoothed with a rolling seven-day window</p></div></div>
        <div className="chart-wrap chart-medium"><ResponsiveContainer width="100%" height="100%"><LineChart data={data?.time_series?.daily_moving_average_kwh || []}><CartesianGrid stroke="#edf1f5" vertical={false} /><XAxis dataKey="date" tickFormatter={(v) => dateLabel(v)} minTickGap={35} tickLine={false} axisLine={false} /><YAxis tickLine={false} axisLine={false} width={48} /><Tooltip formatter={(v) => [`${number(v)} kWh/day`, "7-day mean"]} /><Line dataKey="value" name="Moving average" stroke="#12b89b" strokeWidth={2.5} dot={false} /></LineChart></ResponsiveContainer></div>
      </section>
      <section className="panel math-card"><div className="panel-heading"><div><h2>Correlation & matrix model</h2><p>Computed from the most recent 30-day sample</p></div></div>
        <div className="math-figure"><span>Pearson r · 24-hour lag</span><strong>{number(data?.correlation?.consumption_vs_previous_day, 4)}</strong><small>{data?.correlation?.interpretation}</small></div>
        <div className="matrix-info"><span>Design matrix</span><strong>{data?.linear_algebra?.design_matrix_shape?.join(" × ") || "—"}</strong></div>
        <div className="matrix-info"><span>Gram matrix XᵀX</span><strong>{data?.linear_algebra?.gram_matrix_shape?.join(" × ") || "—"}</strong></div>
      </section>
    </div>
    <section className="panel formula-panel"><div className="panel-heading"><div><h2>Model formulas</h2><p>NumPy least squares and batch gradient descent used in this project.</p></div></div><div className="formula-grid">
      <Formula title="Mean squared error" formula="MSE = (1 / n) Σ (yᵢ − ŷᵢ)²" detail={`Recent-sample regression MSE: ${number(data?.regression?.mse, 6)} kWh²`} />
      <Formula title="Partial derivative" formula="∂MSE / ∂β = (2 / n) Xᵀ(Xβ − y)" detail="The residual gradient is calculated from the least-squares solution." />
      <Formula title="Gradient descent" formula="β ← β − η · ∇β MSE" detail="The custom multivariate regressor uses standardized features and batch updates." />
      <Formula title="Energy conversion" formula="Hourly kWh = Σ minute kW / 60" detail="Measured minute-level active power is aggregated to hourly energy." />
    </div></section>
  </>;
}

function Formula({ title, formula, detail }) {
  return <div className="formula-card"><span>{title}</span><code>{formula}</code><small>{detail}</small></div>;
}

function Models({ data }) {
  const candidates = Object.entries(data?.models || {});
  const selected = data?.selected_model;
  const best = data?.selected_test;
  const multi = data?.recursive_24h_test;
  return <>
    <PageHeading eyebrow="VALIDATION-LED MODEL SELECTION" title="AI model comparison" description="Candidates are ranked on a chronological validation window; the selected model is evaluated on later, unseen test data." />
    <div className="model-selection"><div className="selected-model-mark"><Cpu size={21} /></div><div><span>SELECTED ON VALIDATION RMSE</span><strong>{selected || "Model results unavailable"}</strong></div><div className="selection-metric"><small>Test RMSE</small><strong>{number(best?.rmse, 4)} <i>kWh</i></strong></div><div className="selection-metric"><small>Recursive 24h RMSE</small><strong>{number(multi?.rmse, 4)} <i>kWh</i></strong></div></div>
    <section className="panel table-panel"><div className="panel-heading"><div><h2>Candidate performance</h2><p>Metrics are calculated from actual observations, not hardcoded values.</p></div><span className="unit-tag">ERROR IN kWh</span></div>
      <div className="table-scroll"><table><thead><tr><th>Model</th><th>Validation MAE</th><th>Validation MSE</th><th>Validation RMSE</th><th>Test MAE</th><th>Test MSE</th><th>Test RMSE</th><th>Test R²</th></tr></thead><tbody>{candidates.map(([name, values]) => <tr key={name} className={name === selected ? "selected-row" : ""}><td><strong>{name}</strong>{name === selected && <span className="best-pill">SELECTED</span>}</td><td>{number(values.validation.mae, 4)}</td><td>{number(values.validation.mse, 4)}</td><td>{number(values.validation.rmse, 4)}</td><td>{number(values.test.mae, 4)}</td><td>{number(values.test.mse, 4)}</td><td>{number(values.test.rmse, 4)}</td><td>{number(values.test.r2, 4)}</td></tr>)}</tbody></table></div>
    </section>
    <div className="lower-grid">
      <section className="panel model-chart"><div className="panel-heading"><div><h2>Validation error comparison</h2><p>Lower RMSE indicates a closer fit on validation data.</p></div></div>
        <div className="chart-wrap chart-medium"><ResponsiveContainer width="100%" height="100%"><BarChart data={candidates.map(([name, values]) => ({ name, rmse: values.validation.rmse }))} layout="vertical" margin={{ left: 12, right: 24 }}><CartesianGrid stroke="#edf1f5" horizontal={false} /><XAxis type="number" tickLine={false} axisLine={false} /><YAxis type="category" dataKey="name" width={155} tickLine={false} axisLine={false} fontSize={11} /><Tooltip formatter={(v) => [`${number(v, 4)} kWh`, "Validation RMSE"]} /><Bar dataKey="rmse" radius={[0, 5, 5, 0]}>{candidates.map(([name]) => <Cell key={name} fill={name === selected ? "#12b89b" : "#b9c9dd"} />)}</Bar></BarChart></ResponsiveContainer></div>
      </section>
      <section className="panel method-card"><div className="panel-heading"><div><h2>Evaluation protocol</h2><p>Time-aware and leakage-conscious</p></div><div className="recommend-icon"><Activity size={16} /></div></div>
        <ul className="protocol-list"><li><span>01</span> Chronological 70 / 15 / 15 split</li><li><span>02</span> Select model using validation RMSE</li><li><span>03</span> Refit chosen candidate through validation</li><li><span>04</span> One final score on untouched test period</li><li><span>05</span> 24-hour blocks recursively use predictions only</li></ul>
        <div className="method-note">Training period: {data?.data?.first_hour ? dateLabel(data.data.first_hour, { year: "numeric" }) : "—"} – {data?.data?.train_end ? dateLabel(data.data.train_end, { year: "numeric" }) : "—"}. Test begins {data?.data?.test_start ? dateLabel(data.data.test_start, { year: "numeric" }) : "—"}.</div>
      </section>
    </div>
  </>;
}

function BillCalculator({ averageDaily }) {
  const [form, setForm] = useState({ daily_consumption_kwh: averageDaily || 10, billing_days: 30, tariff_inr_per_kwh: 8, fixed_charge_inr: 0 });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (averageDaily) setForm((value) => ({ ...value, daily_consumption_kwh: Number(averageDaily.toFixed(2)) })); }, [averageDaily]);
  async function calculate(event) {
    event.preventDefault(); setBusy(true); setError("");
    try { setResult((await api.post("/bill", { ...form, daily_consumption_kwh: Number(form.daily_consumption_kwh), billing_days: Number(form.billing_days), tariff_inr_per_kwh: Number(form.tariff_inr_per_kwh), fixed_charge_inr: Number(form.fixed_charge_inr) })).data); }
    catch (e) { setError(errorMessage(e)); } finally { setBusy(false); }
  }
  return <>
    <PageHeading eyebrow="ESTIMATE YOUR ELECTRICITY COST" title="Bill calculator" description="Estimate energy charges with your own daily use, billing period and tariff." />
    <div className="calculator-layout"><section className="panel form-panel"><div className="panel-heading"><div><h2>Bill inputs</h2><p>Adjust values to match your utility rate.</p></div><div className="recommend-icon"><Calculator size={17} /></div></div>
      <form className="stack-form" onSubmit={calculate}>
        <label>Daily consumption <div className="input-unit"><input type="number" min="0.01" step="0.01" required value={form.daily_consumption_kwh} onChange={(e) => setForm({ ...form, daily_consumption_kwh: e.target.value })} /><span>kWh / day</span></div></label>
        <label>Billing period <div className="input-unit"><input type="number" min="1" max="366" required value={form.billing_days} onChange={(e) => setForm({ ...form, billing_days: e.target.value })} /><span>days</span></div></label>
        <label>Energy tariff <div className="input-unit"><input type="number" min="0" step="0.01" required value={form.tariff_inr_per_kwh} onChange={(e) => setForm({ ...form, tariff_inr_per_kwh: e.target.value })} /><span>₹ / kWh</span></div></label>
        <label>Fixed charges <div className="input-unit"><input type="number" min="0" step="1" required value={form.fixed_charge_inr} onChange={(e) => setForm({ ...form, fixed_charge_inr: e.target.value })} /><span>₹ / bill</span></div></label>
        <button className="primary-button" disabled={busy}>{busy ? <LoaderCircle className="spinner" size={17} /> : <Calculator size={17} />} Estimate bill</button>
        {error && <div className="form-error">{error}</div>}
      </form>
    </section>
    <section className="panel bill-result"><div className="result-top"><div className="bill-icon"><CircleDollarSign size={21} /></div><span>ESTIMATED TOTAL</span></div>
      {result ? <><div className="bill-amount">₹{number(result.estimated_total_inr)}</div><p className="result-caption">Estimated for {result.billing_period_days} days at ₹{number(result.tariff_inr_per_kwh)} per kWh.</p><div className="bill-breakdown"><div><span>Energy consumption</span><strong>{number(result.estimated_energy_kwh)} kWh</strong></div><div><span>Energy charges</span><strong>₹{number(result.energy_charge_inr)}</strong></div><div><span>Fixed charges</span><strong>₹{number(result.fixed_charge_inr)}</strong></div></div></> : <div className="empty-result"><span>₹</span><p>Your estimate will appear here</p><small>Uses an explicit flat-rate estimate.</small></div>}
      <div className="note-inline"><Lightbulb size={15} /> {result?.note || "Actual utility bills may include taxes, slabs, demand charges and other fees."}</div>
    </section></div>
  </>;
}

function EnergyOptimization({ recommendations, averageDaily }) {
  const [whatIf, setWhatIf] = useState({ appliance_name: "Air conditioner", power_w: 1500, hours_per_day: 4, days: 30, tariff_inr_per_kwh: 8 });
  const [whatIfResult, setWhatIfResult] = useState(null);
  const [appliance, setAppliance] = useState({ name: "Washing machine", power_w: 500, duration_hours: 1 });
  const [rates, setRates] = useState({ offpeak: 6, peak: 10 });
  const [scheduleResult, setScheduleResult] = useState(null);
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState("");
  async function analyzeAppliance(event) {
    event.preventDefault(); setBusy("whatif"); setErrors({});
    try { setWhatIfResult((await api.post("/what-if", { ...whatIf, power_w: Number(whatIf.power_w), hours_per_day: Number(whatIf.hours_per_day), days: Number(whatIf.days), tariff_inr_per_kwh: Number(whatIf.tariff_inr_per_kwh), baseline_daily_kwh: averageDaily })).data); }
    catch (e) { setErrors({ whatif: errorMessage(e) }); } finally { setBusy(""); }
  }
  async function optimizeSchedule(event) {
    event.preventDefault(); setBusy("schedule"); setErrors({});
    const tariffs = Array.from({ length: 24 }, (_, hour) => hour >= 18 && hour < 22 ? Number(rates.peak) : Number(rates.offpeak));
    try {
      setScheduleResult((await api.post("/optimization", {
        appliances: [{ ...appliance, power_w: Number(appliance.power_w), duration_hours: Number(appliance.duration_hours), allowed_hours: Array.from({ length: 24 }, (_, hour) => hour) }],
        hourly_tariffs_inr_per_kwh: tariffs,
        max_simultaneous_kw: 5,
      })).data);
    } catch (e) { setErrors({ schedule: errorMessage(e) }); } finally { setBusy(""); }
  }
  return <>
    <PageHeading eyebrow="PRACTICAL ENERGY INSIGHTS" title="Energy optimization" description="Test appliance energy impact and shift flexible loads against explicitly assumed time-of-use prices." />
    <div className="optimization-grid">
      <section className="panel form-panel"><div className="panel-heading"><div><h2>Appliance what-if</h2><p>Calculate added energy with E = P × t.</p></div><div className="recommend-icon"><BatteryCharging size={17} /></div></div>
        <form className="stack-form" onSubmit={analyzeAppliance}>
          <label>Appliance name<input type="text" required maxLength="80" value={whatIf.appliance_name} onChange={(e) => setWhatIf({ ...whatIf, appliance_name: e.target.value })} /></label>
          <label>Power rating <div className="input-unit"><input type="number" min="1" required value={whatIf.power_w} onChange={(e) => setWhatIf({ ...whatIf, power_w: e.target.value })} /><span>watts</span></div></label>
          <label>Usage <div className="input-unit"><input type="number" min="0.1" max="24" step="0.1" required value={whatIf.hours_per_day} onChange={(e) => setWhatIf({ ...whatIf, hours_per_day: e.target.value })} /><span>hours / day</span></div></label>
          <div className="form-row"><label>Days<input type="number" min="1" max="366" required value={whatIf.days} onChange={(e) => setWhatIf({ ...whatIf, days: e.target.value })} /></label><label>Tariff · ₹/kWh<input type="number" min="0" step="0.1" required value={whatIf.tariff_inr_per_kwh} onChange={(e) => setWhatIf({ ...whatIf, tariff_inr_per_kwh: e.target.value })} /></label></div>
          <button className="primary-button" disabled={busy === "whatif"}>{busy === "whatif" ? <LoaderCircle className="spinner" size={17} /> : <Activity size={17} />} Calculate impact</button>
          {errors.whatif && <div className="form-error">{errors.whatif}</div>}
        </form>
        {whatIfResult && <div className="impact-result"><div><span>Added energy · period</span><strong>{number(whatIfResult.additional_energy_kwh_for_period)} kWh</strong></div><div><span>Estimated added cost</span><strong>₹{number(whatIfResult.estimated_added_cost_inr)}</strong></div><div><span>Increase vs baseline</span><strong>{number(whatIfResult.increase_percent_of_baseline)}%</strong></div><small>{whatIfResult.assumption}</small></div>}
      </section>

      <section className="panel form-panel scheduler-panel"><div className="panel-heading"><div><h2>Appliance scheduling</h2><p>Linear programming assigns appliance run time to lower-cost hours.</p></div><div className="recommend-icon"><SlidersHorizontal size={17} /></div></div>
        <div className="assumption-banner"><Lightbulb size={15} /> Illustrative tariff assumptions only. Savings compare against an assumed high-tariff schedule, not your measured bill or current routine.</div>
        <form className="stack-form" onSubmit={optimizeSchedule}>
          <label>Appliance<input type="text" required value={appliance.name} onChange={(e) => setAppliance({ ...appliance, name: e.target.value })} /></label>
          <div className="form-row"><label>Power · watts<input type="number" min="1" required value={appliance.power_w} onChange={(e) => setAppliance({ ...appliance, power_w: e.target.value })} /></label><label>Run time · hours<input type="number" min="0.1" max="24" step="0.1" required value={appliance.duration_hours} onChange={(e) => setAppliance({ ...appliance, duration_hours: e.target.value })} /></label></div>
          <div className="form-row"><label>Off-peak · ₹/kWh<input type="number" min="0" step="0.1" value={rates.offpeak} onChange={(e) => setRates({ ...rates, offpeak: e.target.value })} /></label><label>Peak · ₹/kWh<input type="number" min="0" step="0.1" value={rates.peak} onChange={(e) => setRates({ ...rates, peak: e.target.value })} /></label></div>
          <button className="secondary-button" disabled={busy === "schedule"}>{busy === "schedule" ? <LoaderCircle className="spinner" size={17} /> : <SlidersHorizontal size={17} />} Find lower-cost schedule</button>
          {errors.schedule && <div className="form-error">{errors.schedule}</div>}
        </form>
        {scheduleResult && <div className="schedule-result"><div className="schedule-hours"><span>Suggested hourly allocation</span><strong>{scheduleResult.schedule[0]?.optimized_slots.map((slot) => `${String(slot.hour).padStart(2, "0")}:00 (${number(slot.allocated_hours, 2)}h)`).join(", ") || "—"}</strong><small>{number(scheduleResult.total_energy_kwh)} kWh · same total usage</small></div><div className="schedule-cost"><div><span>Assumed high-tariff reference</span><strong>₹{number(scheduleResult.baseline_cost_inr)}</strong></div><div><span>Optimized schedule cost</span><strong>₹{number(scheduleResult.optimized_cost_inr)}</strong></div><div><span>Estimated cost savings</span><strong>₹{number(scheduleResult.estimated_cost_savings_inr)}</strong></div><div><span>Energy saved</span><strong>{number(scheduleResult.energy_savings_kwh)} kWh</strong></div><small>{scheduleResult.baseline_policy} {scheduleResult.interpretation}</small></div></div>}
      </section>
    </div>
    <div className="lower-grid">
      <section className="panel recommendation-panel"><div className="panel-heading"><div><h2>Measured usage signals</h2><p>Recent 30-day historical pattern</p></div><div className="recommend-icon"><Gauge size={17} /></div></div><div className="insight-stat"><span>Average daily energy</span><strong>{number(averageDaily)} <small>kWh/day</small></strong></div><div className="insight-stat"><span>Highest average hour</span><strong>{String(recommendations?.highest_average_hour ?? "—").padStart(2, "0")}:00</strong></div></section>
      <section className="panel recommendation-panel"><div className="panel-heading"><div><h2>Recommendation</h2><p>Evidence-led, no guaranteed savings</p></div><div className="recommend-icon"><Lightbulb size={17} /></div></div>{recommendations?.recommendations?.map((item) => <div key={item.category} className="recommendation-row"><strong>{item.category}</strong><p>{item.message}</p><small>{item.basis}</small></div>)}</section>
    </div>
  </>;
}

export default App;
