# ModeShift Lab

A multimodal freight model for testing infrastructure and policy interventions on India's East Coast corridor, developed from the Beyond_Logic concept note for the NLDSL Freight Transport Model challenge.

The prototype will compare a reference network with an intervention and show where new dedicated-corridor traffic came from, how many road truck-kilometres changed, and how much the scenario costs. Start with the [implementation task](implementation-issue.md). The [original concept note](Beyond_Logic_27Nov2026_FreightModel.pdf) and its [searchable transcript](concept-note-transcript.txt) record the proposal.

## Run the planner

From this directory run `python3 server.py --port 8722` with Python 3.9 or later, then open http://127.0.0.1:8722. The local scenario engine and seeded demo use the Python standard library. Run `python3 -m unittest -v` for regression checks.

Choose **DFC feeder only**, set capacity to **100 t/day**, and run the comparison. One hundred tonnes move from conventional rail to the feeder. The two paths use the same access legs and operating assumptions in this fixture, so truck-kilometres avoided equal zero. Switch to **Multimodal terminal** to shorten road access and reduce handling costs. The policy brief and GeoJSON downloads preserve the applied inputs and run identifier.

## Data and assumptions

The two commodity OD cells contain 3,000 illustrative tonnes/day. The corridor file records node coordinates, route lengths, tariff assumptions, speeds, handling, delays and emissions factors. The supplied research note informed the cost assumptions. Planned feeder services and inland links are scenario assumptions. GeoJSON lines depict schematic connections. The official October 2026 IHMCL snapshot provides aggregate toll-plaza context. Use `tools/fetch_public_report.py` to retrieve and validate its source report. Attaching these observations to OD cells for calibration requires vehicle classification and screenline mapping.

The engine couples baseline and scenario choices with identical random draws per commodity OD and one-tonne shipment. Feeder capacity is allocated in fixture order. Daily mode shares include access tonne-km. Modeled road truck-km assume 20 tonnes per vehicle and 80% utilization. The eight-seed range describes seed sensitivity. It does not estimate field prediction error. The benefit–cost ratio uses modeled resource-cost differences, 300 operating days per year, 15 years, an 8% discount rate and annual operating costs of 2.5% of capex. Scenarios with new demand require a separate benefits appraisal.

## Runtime boundaries

The synchronous prototype validates scenario input, bounds request size and caches up to 64 normalized runs per process. Each assignment supports up to 25,000 one-tonne shipments across the whole corridor. Oversized scenarios fail before shipment allocation. A larger deployment needs weighted cohorts or flow aggregation, calibration with held-out observations, and a bounded worker queue before national roll-out. The complete competition scope and outstanding integration requirements are in the implementation task.

## Participant catalogue provenance

The signed-in [Freight Transport Model catalogue](https://digitwingrandchallenge.nldsl.in/portal/data-sources) lists [IHMCL ETC Transaction Reports](https://ihmcl.co.in/etc-transaction-reports/) for monthly plaza counts by vehicle class. The October 2026 excerpt in this application is from that report series. The OD demand, routes, coefficients and resulting impacts are illustrative test inputs and outputs.

## Observed-data workspace

The default page at `/` reads the October 2026 IHMCL counts for 35 reporting plazas in the Bhubaneswar regional office. The 7,865,632 transactions reconcile across six published vehicle classes. A planner can inspect regional class totals, compare an individual plaza's class shares against the region in percentage points, and download the full analysis with source and snapshot hashes. The counts represent ETC passage events. Repeated vehicles, multiple plazas on a single journey and the combined bus/truck category make direct conversion to freight tonnes inappropriate.

`GET /api/observed` returns the observed analysis; `POST /api/observed/scenarios` returns HTTP 422 with missing measured inputs and their units. Inputs include commodity OD tonnage, calibrated modal volumes, payload and empty-running rates, route lengths, terminal capacities, costs and emission factors. The seeded scenario explorer is available at `/demo`; its forecasts and GeoJSON are explicitly synthetic. The observed workspace runs without private credentials after checkout.

Run `python3 tools/fetch_public_report.py` to check the source PDF against its pinned SHA-256. Counts are identified by month, combined plaza/project-office label, regional office and vehicle class. For production ingestion, persist these dimensions with a stable plaza identifier and report revision.

The observed export also includes MoPSW Transport Research Wing advance estimates in tonnes of coastal and overseas cargo handled at Paradip and Visakhapatnam in October 2026, with October 2025 comparators. Percentage changes use each port and traffic type's previous October tonnage. Summing these handling events across ports cannot identify shipments travelling between them.

## Run a measured corridor intervention

Use **Run your corridor data** on the observed workspace or run `python3 measured.py path/to/bundle.json`. The same engine powers `POST /api/measured/run`. The [input contract](web/measured-format.txt) specifies required source links, field units, reporting period, shipment OD, commodity, routes, per-leg factors and capacities. It rejects incomplete, disconnected, contradictory and oversized inputs. Store the input bundle alongside the returned fingerprint and results to reproduce a run. Imported measurements are supplied by the operator; checking that a cited record supports each number is a separate provenance review.

The baseline follows measured shipment paths. The counterfactual uses least-charge routing with deterministic demand ordering and shared residual capacity. Exports report transitions in tonnes, all access-leg tonne-km, truck-km adjusted for payload and empty running, CO₂e, charges, and unserved demand. An incomplete assignment withholds net savings. Keep observed portal totals as independent benchmarks because their regional and port-level aggregation cannot identify freight diversion.
