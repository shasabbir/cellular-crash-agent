# Nominal held-out evaluation

Protocol v4 `933f7caaab0a6fd05189016c856831967e2793e1b885948240850675cc5da3f2`

All 350 triplets passed file verification. Both endpoints were recomputed from the 48 fully exposed telemetry epochs for all 1,050 records. The primary analysis includes 300 disrupted seeds with equal family weights. The 50 clean controls are descriptive.

## Ordered comparisons

Negative differences favor P on both endpoints. The critical contrast is P minus control. Ordinary loss is control minus P in percentage points. The joint test requires both upper bounds below their respective thresholds of zero seconds and five percentage points. Intervals use 10,000 paired, family-stratified bootstrap draws with seed 18753.

|Contrast|Endpoint|Estimate|Two-sided 95% interval|One-sided 95% upper|
|---|---|---:|---:|---:|
|P-vs-B2|deficit_seconds|-0.3422|[-0.6872, -0.0067]|-0.0547|
|P-vs-B2|ordinary_loss_pp|-6.3268|[-6.9140, -5.7696]|-5.8657|
|P-vs-B2M|deficit_seconds|-0.1419|[-0.3383, 0.0556]|0.0247|
|P-vs-B2M|ordinary_loss_pp|-2.4660|[-3.0305, -1.9221]|-2.0143|

P-vs-B2 is confirmatory and passes the joint test.

|Family|Deficit (s)|Ordinary loss (pp)|Deficit omitting family (s)|Loss omitting family (pp)|
|---|---:|---:|---:|---:|
|cell_outage|0.3050|-4.2894|-0.4717|-6.7343|
|cascade|-1.0383|-22.8472|-0.2030|-3.0227|
|backhaul|-3.1867|0.2824|0.2267|-7.6486|
|surge|0.1900|-0.4699|-0.4487|-7.4981|
|backup|0.7883|-8.9977|-0.5683|-5.7926|
|compound|0.8883|-1.6389|-0.5883|-7.2644|

P-vs-B2M is confirmatory and does not pass the joint test.

|Family|Deficit (s)|Ordinary loss (pp)|Deficit omitting family (s)|Loss omitting family (pp)|
|---|---:|---:|---:|---:|
|cell_outage|0.3050|-4.2894|-0.2313|-2.1014|
|cascade|0.0917|0.1343|-0.1887|-2.9861|
|backhaul|-3.1867|0.2824|0.4670|-3.0157|
|surge|0.1900|-0.4699|-0.2083|-2.8653|
|backup|0.7883|-8.9977|-0.3280|-1.1597|
|compound|0.9600|-1.4560|-0.3623|-2.6681|

Family estimates are descriptive. All leave-one-family-out estimates use the other five disruption families.

## Disrupted

|Metric|P|B2|B2M|
|---|---:|---:|---:|
|critical_deficit_seconds (mean)|6.18833|6.53056|6.33028|
|protected_time_mean (mean)|0.61762|0.55435|0.59296|
|simulated_radio_site_energy_j (mean)|1225.86110|1223.17730|1225.21234|
|apply_requests (sum)|430|1028|995|
|applied_or_scheduled (sum)|430|1028|995|
|verification_breaches (sum)|86|580|501|
|rollback_requests (sum)|82|532|453|
|rollback_acknowledgements (sum)|66|495|416|
|rollback_confirmations (sum)|66|495|416|
|rollback_offline (sum)|4|48|48|
|rollback_rejected (sum)|16|37|37|
|rollback_infeasible (sum)|0|0|0|
|rollback_unconfirmed (sum)|0|0|0|
|rollback_pending_at_stop (sum)|0|0|0|
|rollback_failures (sum)|20|85|85|
|late_starved_users (sum)|1498|2567|1685|
|late_zero_epochs (sum)|1193|2202|1194|
|late_worst_gap (max)|24|24|24|
|late_protected (mean)|0.58970|0.50667|0.55793|
|rotations (sum)|50|0|50|
|rescue_attempts (sum)|82|0|77|

## Cell outage

|Metric|P|B2|B2M|
|---|---:|---:|---:|
|critical_deficit_seconds (mean)|5.95833|5.65333|5.65333|
|protected_time_mean (mean)|0.84484|0.80194|0.80194|
|simulated_radio_site_energy_j (mean)|1195.68608|1196.56107|1196.56107|
|apply_requests (sum)|34|193|193|
|applied_or_scheduled (sum)|34|193|193|
|verification_breaches (sum)|19|120|120|
|rollback_requests (sum)|19|120|120|
|rollback_acknowledgements (sum)|18|118|118|
|rollback_confirmations (sum)|18|118|118|
|rollback_offline (sum)|0|0|0|
|rollback_rejected (sum)|1|2|2|
|rollback_infeasible (sum)|0|0|0|
|rollback_unconfirmed (sum)|0|0|0|
|rollback_pending_at_stop (sum)|0|0|0|
|rollback_failures (sum)|1|2|2|
|late_starved_users (sum)|68|119|119|
|late_zero_epochs (sum)|0|0|0|
|late_worst_gap (max)|24|24|24|
|late_protected (mean)|0.85671|0.80236|0.80236|
|rotations (sum)|0|0|0|
|rescue_attempts (sum)|0|0|0|

## Cascade

|Metric|P|B2|B2M|
|---|---:|---:|---:|
|critical_deficit_seconds (mean)|7.47500|8.51333|7.38333|
|protected_time_mean (mean)|0.35903|0.13056|0.36037|
|simulated_radio_site_energy_j (mean)|851.86627|834.41346|846.81120|
|apply_requests (sum)|151|189|179|
|applied_or_scheduled (sum)|151|189|179|
|verification_breaches (sum)|35|124|68|
|rollback_requests (sum)|31|104|48|
|rollback_acknowledgements (sum)|31|104|48|
|rollback_confirmations (sum)|31|104|48|
|rollback_offline (sum)|4|20|20|
|rollback_rejected (sum)|0|0|0|
|rollback_infeasible (sum)|0|0|0|
|rollback_unconfirmed (sum)|0|0|0|
|rollback_pending_at_stop (sum)|0|0|0|
|rollback_failures (sum)|4|20|20|
|late_starved_users (sum)|15|896|14|
|late_zero_epochs (sum)|1|1008|0|
|late_worst_gap (max)|24|24|24|
|late_protected (mean)|0.32616|0.01861|0.32620|
|rotations (sum)|50|0|50|
|rescue_attempts (sum)|82|0|77|

## Backhaul

|Metric|P|B2|B2M|
|---|---:|---:|---:|
|critical_deficit_seconds (mean)|6.74833|9.93500|9.93500|
|protected_time_mean (mean)|0.76759|0.77042|0.77042|
|simulated_radio_site_energy_j (mean)|1590.71319|1590.78819|1590.78819|
|apply_requests (sum)|167|200|200|
|applied_or_scheduled (sum)|167|200|200|
|verification_breaches (sum)|5|68|68|
|rollback_requests (sum)|5|68|68|
|rollback_acknowledgements (sum)|0|63|63|
|rollback_confirmations (sum)|0|63|63|
|rollback_offline (sum)|0|0|0|
|rollback_rejected (sum)|5|5|5|
|rollback_infeasible (sum)|0|0|0|
|rollback_unconfirmed (sum)|0|0|0|
|rollback_pending_at_stop (sum)|0|0|0|
|rollback_failures (sum)|5|5|5|
|late_starved_users (sum)|210|207|207|
|late_zero_epochs (sum)|0|0|0|
|late_worst_gap (max)|24|24|24|
|late_protected (mean)|0.76347|0.76681|0.76681|
|rotations (sum)|0|0|0|
|rescue_attempts (sum)|0|0|0|

## Surge

|Metric|P|B2|B2M|
|---|---:|---:|---:|
|critical_deficit_seconds (mean)|0.80167|0.61167|0.61167|
|protected_time_mean (mean)|0.73333|0.72863|0.72863|
|simulated_radio_site_energy_j (mean)|1590.71319|1590.75069|1590.75069|
|apply_requests (sum)|19|46|46|
|applied_or_scheduled (sum)|19|46|46|
|verification_breaches (sum)|9|23|23|
|rollback_requests (sum)|9|23|23|
|rollback_acknowledgements (sum)|9|23|23|
|rollback_confirmations (sum)|9|23|23|
|rollback_offline (sum)|0|0|0|
|rollback_rejected (sum)|0|0|0|
|rollback_infeasible (sum)|0|0|0|
|rollback_unconfirmed (sum)|0|0|0|
|rollback_pending_at_stop (sum)|0|0|0|
|rollback_failures (sum)|0|0|0|
|late_starved_users (sum)|252|244|244|
|late_zero_epochs (sum)|0|0|0|
|late_worst_gap (max)|24|24|24|
|late_protected (mean)|0.71981|0.71634|0.71634|
|rotations (sum)|0|0|0|
|rescue_attempts (sum)|0|0|0|

## Backup

|Metric|P|B2|B2M|
|---|---:|---:|---:|
|critical_deficit_seconds (mean)|5.64833|4.86000|4.86000|
|protected_time_mean (mean)|0.87632|0.78634|0.78634|
|simulated_radio_site_energy_j (mean)|1242.47956|1243.25455|1243.25455|
|apply_requests (sum)|2|200|200|
|applied_or_scheduled (sum)|2|200|200|
|verification_breaches (sum)|1|106|106|
|rollback_requests (sum)|1|103|103|
|rollback_acknowledgements (sum)|1|102|102|
|rollback_confirmations (sum)|1|102|102|
|rollback_offline (sum)|0|3|3|
|rollback_rejected (sum)|0|1|1|
|rollback_infeasible (sum)|0|0|0|
|rollback_unconfirmed (sum)|0|0|0|
|rollback_pending_at_stop (sum)|0|0|0|
|rollback_failures (sum)|0|4|4|
|late_starved_users (sum)|54|201|201|
|late_zero_epochs (sum)|0|0|0|
|late_worst_gap (max)|24|24|24|
|late_protected (mean)|0.87162|0.73560|0.73560|
|rotations (sum)|0|0|0|
|rescue_attempts (sum)|0|0|0|

## Compound

|Metric|P|B2|B2M|
|---|---:|---:|---:|
|critical_deficit_seconds (mean)|10.49833|9.61000|9.53833|
|protected_time_mean (mean)|0.12458|0.10819|0.11002|
|simulated_radio_site_energy_j (mean)|883.70831|883.29582|883.10832|
|apply_requests (sum)|57|200|177|
|applied_or_scheduled (sum)|57|200|177|
|verification_breaches (sum)|17|139|116|
|rollback_requests (sum)|17|114|91|
|rollback_acknowledgements (sum)|7|85|62|
|rollback_confirmations (sum)|7|85|62|
|rollback_offline (sum)|0|25|25|
|rollback_rejected (sum)|10|29|29|
|rollback_infeasible (sum)|0|0|0|
|rollback_unconfirmed (sum)|0|0|0|
|rollback_pending_at_stop (sum)|0|0|0|
|rollback_failures (sum)|10|54|54|
|late_starved_users (sum)|899|900|900|
|late_zero_epochs (sum)|1192|1194|1194|
|late_worst_gap (max)|24|24|24|
|late_protected (mean)|0.00042|0.00028|0.00028|
|rotations (sum)|0|0|0|
|rescue_attempts (sum)|0|0|0|

## Clean

|Metric|P|B2|B2M|
|---|---:|---:|---:|
|critical_deficit_seconds (mean)|0.32667|0.23667|0.23667|
|protected_time_mean (mean)|0.98697|0.98891|0.98891|
|simulated_radio_site_energy_j (mean)|1590.71319|1590.71319|1590.71319|
|apply_requests (sum)|6|45|45|
|applied_or_scheduled (sum)|6|45|45|
|verification_breaches (sum)|1|2|2|
|rollback_requests (sum)|1|2|2|
|rollback_acknowledgements (sum)|1|2|2|
|rollback_confirmations (sum)|1|2|2|
|rollback_offline (sum)|0|0|0|
|rollback_rejected (sum)|0|0|0|
|rollback_infeasible (sum)|0|0|0|
|rollback_unconfirmed (sum)|0|0|0|
|rollback_pending_at_stop (sum)|0|0|0|
|rollback_failures (sum)|0|0|0|
|late_starved_users (sum)|10|5|5|
|late_zero_epochs (sum)|0|0|0|
|late_worst_gap (max)|16|8|8|
|late_protected (mean)|0.97917|0.98259|0.98259|
|rotations (sum)|0|0|0|
|rescue_attempts (sum)|0|0|0|

Late metrics cover the final 24 epochs of the evaluation window. Starved users count user-episode instances with at least six consecutive misses under continuous connectivity and demand. Worst gap is measured in epochs. Unavailable rollback targets remain unresolved.

[Resource audit](nominal-audit.json) | [Per-record resource usage](nominal-resources.csv) | [Paired endpoints](nominal-endpoints.csv) | [Frozen analysis](../nominal-analysis.json)
