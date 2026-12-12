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
