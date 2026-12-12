const el = id => document.getElementById(id);
const format = (value, digits=0) => Number(value).toLocaleString("en-IN",{maximumFractionDigits:digits});
const names = {road:"Road",rail:"Conventional rail",dfc:"DFC feeder",coastal:"Coastal",inland:"Inland waterway",new:"New demand"};
const projects = {terminal:"Multimodal terminal",feeder:"DFC feeder only",reference:"Reference network"};
const controls = [
  ["tariff","Rail tariff change",-40,40,0,1,"%","controls"],
  ["capacity","DFC capacity",0,5000,1600,100," t/day","controls"],
  ["carbon","Carbon price",0,6000,0,100," ₹/tCO₂","extra"],
  ["toll","Road toll",0,3,0,.1," ₹/t-km","extra"],
  ["coastal","Coastal incentive",0,40,0,1,"%","extra"],
  ["growth","Demand growth",0,40,0,1,"%","extra"],
  ["ev","Electric truck share",0,100,0,1,"%","extra"]
];
for (const [id,title,min,max,value,step,unit,section] of controls) {
  const label=document.createElement("label"), output=document.createElement("output"), input=document.createElement("input");
  label.htmlFor=id; label.append(title,output); output.htmlFor=id;
  Object.assign(input,{type:"range",id,name:id,min,max,step,value});
  const update=()=>{output.value=format(input.value,1)+unit};
  input.addEventListener("input",update); update();
  el(section).append(label,input);
}
let result;
function tableRow(parent, values) {
  const row=parent.insertRow();
  for(const value of values) row.insertCell().textContent=value;
}
async function post(endpoint, data) {
  const response=await fetch("/api/"+endpoint,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
  if(!response.ok) throw new Error("Model request failed ("+response.status+")");
  return response.json();
}
function draw(r) {
  el("active").textContent=projects[r.inputs.project];
  el("metrics").replaceChildren();
  for(const [value,label] of [[format(r.changes.truck_km),"Truck-km avoided"],[format(r.changes.co2,1)+" t","CO₂ avoided"],[r.bcr===null?"N/A":format(r.bcr,2)+"×","Benefit–cost ratio"]]) {
    const block=document.createElement("div"),number=document.createElement("strong"),title=document.createElement("span");
    number.textContent=value; title.textContent=label; block.append(number,title); el("metrics").append(block);
  }
  const shifted=r.transitions.filter(t=>t.origin!==t.destination);
  el("transitions").replaceChildren();
  for(const t of shifted) tableRow(el("transitions"),[names[t.origin],names[t.destination],format(t.tonnes)]);
  if(!shifted.length) tableRow(el("transitions"),["Baseline replicated","No transfers","0"]);
  const sums=[0,0];
  for(const pair of Object.values(r.tonne_km)) pair.forEach((v,i)=>sums[i]+=v);
  el("shares").replaceChildren();
  for(const [mode,pair] of Object.entries(r.tonne_km)) tableRow(el("shares"),[names[mode],...pair.map((v,i)=>format(v/sums[i]*100,1)+"%")]);
  el("uncertainty").textContent="CO₂ avoided across eight paired fixture seeds: "+r.co2_range.map(v=>format(v,1)).join(" to ")+" t/day. Daily logistics cost change: ₹"+format(-r.changes.cost)+".";
  el("runid").textContent=r.version+" / "+r.run_id;
}
async function compare(event) {
  event?.preventDefault();
  const data=Object.fromEntries(new FormData(el("parameters")));
  for(const [id] of controls) data[id]=Number(data[id]);
  const form=el("parameters"), button=form.querySelector("button");
  button.disabled=true;
  el("status").textContent="Running paired scenarios…";
  try { const next=await post("scenarios",data); draw(next); result=next; el("status").textContent="Comparison ready."; el("brief").disabled=el("geo").disabled=false; }
  catch (error) { el("status").textContent=error.message; }
  finally { button.disabled=false; }
}
function download(filename, content, type) {
  const url=URL.createObjectURL(new Blob([content],{type}));
  const link=document.createElement("a"); link.href=url; link.download=filename; link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
el("brief").onclick=()=>{
  const r=result;
  const lines=["ModeShift Lab | East Coast policy brief",projects[r.inputs.project],r.provenance,
    "Daily truck-km avoided: "+format(r.changes.truck_km),"Daily CO₂ avoided (t): "+format(r.changes.co2,2),
    "Projected logistics cost change (₹/day): "+format(-r.changes.cost),"Modeled benefit–cost ratio: "+(r.bcr===null?"Unavailable":format(r.bcr,2)),
    "Reproducible scenario and all matched flows",JSON.stringify(r,null,2)];
  download("policy-brief-"+r.run_id+".txt",lines.join("\n\n"),"text/plain");
};
el("geo").onclick=async()=>{
  const r=result;
  try {download("corridor-"+r.run_id+".geojson",JSON.stringify(await post("geojson",r.inputs),null,2),"application/geo+json");}
  catch(error){el("status").textContent=error.message;}
};
el("parameters").addEventListener("input",()=>{if(result) el("status").textContent="Run comparison to apply changes.";});
el("parameters").addEventListener("submit",compare);
compare();

async function loadObservations() {
  const response = await fetch("/api/plazas");
  if (!response.ok) throw new Error("Could not load the monthly plaza observations.");
  const rows = await response.json();
  const selector = el("plaza");
  for (const row of rows) selector.add(new Option(row.plaza_and_piu));
  const classes = {car_jeep:"Car or jeep", lcv:"Light commercial", bus_truck:"Bus or two-axle truck",
    three_axle:"Three axles", four_to_six_axle:"Four to six axles", osv:"Oversized vehicle"};
  function update() {
    const row = rows[selector.selectedIndex];
    el("counts").replaceChildren();
    for (const [key, name] of Object.entries(classes)) tableRow(el("counts"), [name, format(row[key])]);
  }
  selector.disabled = false;
  selector.addEventListener("change", update);
  update();
}
loadObservations().catch(error => { el("obs-status").textContent = error.message; });
