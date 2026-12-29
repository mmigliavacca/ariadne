# Metrics

These definitions apply to requirements, simulations and tests. Report every metric for each scenario, with its spread over the seeds and its worst case.

| Metric | Unit | Definition |
|---|---|---|
| Path | none | A sequence of working links between a person's device and the base station at a given moment. |
| Delivery ratio | % | Different messages received at the destination within their time limit, divided by different messages created. Repeated copies count once. Alarms and status are reported separately. |
| Alarm delivery ratio while a path exists | % | As above, counting only alarms for which a path existed for the whole time limit after the trigger. Always report the number of alarms left out. |
| Latency | s | Time from the event at the source to its display at the destination, including waiting, forwarding and repetitions. Report the median, the 99th percentile and the maximum. Undelivered messages are counted in the delivery ratio, never dropped without mention. |
| Coverage | % | Positions along the route from which a path exists, divided by all positions tested. Positions are 5 m apart or less. |
| Energy per node | J | Energy taken from the battery over one mission, for each device. Report the worst device as well as the mean. |
| Recovery time | s | Time from the loss of a node until every device that had a path has one again. If it never happens, report "not recovered". Relays collected on purpose are not losses. |
| False contact-lost alarms | alarms per mission | Contact-lost alarms raised for a person whose device works and has a path. |
| False offline reports | reports per 8 h | Times a working relay is reported as not online. Relays beyond an interruption are reported as unknown, and not counted. |
| Time to report a lost relay | s | Time from the loss of a relay to the report at the base station. |
| Share of the time in transmission | % | Airtime of one node in a round, divided by the time from the start of that round to the next. Report the busiest node. It is compared with the duty cycle limit of the band. |
| Overlaps | per 100 000 messages | Messages sent less than the switching time after the end of the previous one, or before it, divided by the messages sent. |
| Relays needed | none | Relays placed to cover the whole route with a given placing rule. Report the median over the simulated tunnels and the value not exceeded in 90 % of them. |
| Reach with N relays | m | Distance from the entrance to the last relay when N have been placed, 50, 75 or 100, or the whole route if fewer are enough. |
| Time shown to the entrance | s | Longest time of the last minute, on a person's device, from the turn before a message to its known arrival at the base station. A message that is lost arrives with the first later one that does. |
| Time without a path while collecting | % | Share of the walk between two relays in which the last person has no path. |
| Green at the first try | % | Relays that hear the last two well in the first spot after the signal to place one, divided by the relays placed. |
| Time after the signal | s | From the signal to place a relay to its green light: walking back and one round for each try. |
