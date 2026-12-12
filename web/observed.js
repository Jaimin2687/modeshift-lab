const get = id => document.getElementById(id);
const numbers = new Intl.NumberFormat("en-IN");
const percent = new Intl.NumberFormat("en-IN", {maximumFractionDigits: 1});
function ratio(part, total) {
  return total === 0 ? null : 100 * part / total;
}
function cell(row, value) {
  row.insertCell().textContent = value;
}
async function initialise() {
  const response = await fetch("/api/observed");
  if (!response.ok) throw Error("The observed traffic snapshot could not be loaded.");
  const data = await response.json();
  get("total").textContent = numbers.format(data.transactions);
  get("coverage").textContent = "FASTag transactions across "+data.plazas.length+" reporting plazas";
  const peak = Math.max(1,...Object.values(data.class_totals));
  for (const [key,label] of Object.entries(data.classes)) {
    const row = document.createElement("div"), name = document.createElement("span");
    const track = document.createElement("div"), bar = document.createElement("i"), number = document.createElement("strong");
    row.className = "chart-row"; track.className = "track"; name.textContent = label;
    bar.style.width = (100 * data.class_totals[key] / peak)+"%";
    number.textContent = numbers.format(data.class_totals[key]); track.append(bar);
    row.append(name, track, number); get("bars").append(row);
  }
  const select = get("plaza");
  data.plazas.forEach((p,i) => select.add(new Option(p.plaza, i)));
  function showPlaza() {
    const p = data.plazas[select.selectedIndex];
    get("summary").textContent = numbers.format(p.transactions)+" crossings · "+percent.format(ratio(p.transactions,data.transactions))+"% of regional volume";
    get("counts").replaceChildren();
    for (const [key,label] of Object.entries(data.classes)) {
      const row = get("counts").insertRow(), local = ratio(p.classes[key],p.transactions);
      const gap = local === null ? null : local - ratio(data.class_totals[key], data.transactions);
      cell(row,label); cell(row,numbers.format(p.classes[key]));
      cell(row,gap===null?"—":(gap>0?"+":"")+percent.format(gap)+" pp");
    }
  }
  select.addEventListener("change", showPlaza);
  showPlaza();
  const ports = data.port_cargo;
  get("ports-source").href = ports.source_url;
  for (const port of ports.ports) {
    for (const traffic of ["coastal","overseas"]) {
      const current = port[traffic+"_tonnes"], prior = port["prior_"+traffic+"_tonnes"];
      const change = ratio(current-prior, prior);
      const row = get("port-cargo").insertRow();
      cell(row,port.name+" / "+traffic);
      cell(row,numbers.format(prior)); cell(row,numbers.format(current));
      cell(row,change===null?"—":(change>=0?"+":"")+percent.format(change)+"%");
    }
  }
  for (const gap of data.forecast.missing_inputs) {
    const li = document.createElement("li"); li.textContent = gap.field+" ("+gap.unit+")"; get("gaps").append(li);
  }
  get("export").onclick = () => {
    const url = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));
    const link = document.createElement("a"); link.href=url; link.download="ihmcl-bhubaneswar-"+data.period+".json"; link.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
    get("export-status").textContent="Export prepared for "+data.plazas.length+" plazas.";
  };
  get("export").disabled=false; get("results").hidden=false; get("status").textContent="";
}
initialise().catch(error=>get("status").textContent=error.message);

let imported;
const input = get("bundle"), submit = get("import-form").querySelector("button");
input.addEventListener("change", () => {
  imported = null;
  get("import-out").hidden = true;
  get("import-status").textContent = "";
});
get("import-form").addEventListener("submit", async event => {
  event.preventDefault();
  const file = input.files[0];
  if (!file) return;
  get("import-out").hidden = true;
  get("import-status").textContent = "Checking source references and feasible paths…";
  input.disabled = submit.disabled = true;
  try {
    if (file.size > 2000000) throw Error("The input is larger than 2 MB.");
    const response = await fetch("/api/measured/run",{method:"POST", headers:{"Content-Type":"application/json"}, body: file});
    const data = await response.json();
    if (!response.ok) throw Error(data.error || "Could not evaluate input");
    imported = data;
    get("import-metrics").replaceChildren();
    for (const [key,label] of Object.entries({tonnes:"Served tonnes",tonne_km:"Tonne-km",truck_km:"Truck-km",co2e_tonnes:"Tonnes CO₂e",charge_inr:"Transport charge (₹)"})) {
      const row = get("import-metrics").insertRow();
      cell(row,label); cell(row,numbers.format(data.baseline[key])); cell(row,numbers.format(data.scenario[key]));
    }
    get("import-status").textContent = data.policy.name+" · "+data.start+" to "+data.end+" · "+numbers.format(data.unserved_tonnes)+" unserved tonnes";
    get("import-out").hidden = false;
  } catch (error) {
    imported = null;
    get("import-status").textContent = error.message;
  } finally {input.disabled = submit.disabled = false;}
});
get("import-export").addEventListener("click", () => {
  if (!imported) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(imported,null,2)], {type:"application/json"}));
  const anchor = document.createElement("a");
  anchor.href = url; anchor.download = "measured-"+imported.input_sha256.slice(0,12)+".json";
  anchor.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
});
