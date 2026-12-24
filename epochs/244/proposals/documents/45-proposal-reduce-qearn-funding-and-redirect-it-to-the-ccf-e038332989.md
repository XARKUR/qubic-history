# Proposal: Reduce Qearn Funding and Redirect It to the CCF


## 1. Metadata

| | |
|---|---|
| Author | QubicMaxi |
| Date / Epoch | 244 |
| Version | v1.3 |
| Voters | Computors |
| Emission | 225B QU per epoch |
| Current Qearn funding | 12.25% of emission (25.35B) |
| Current CCF funding | 8% of emission (18B) |

**Options:** 

| Option | Qearn funding | Burn | Send to CCF |
|---|---|---|---|
| 0 | No change | No change | No change |
| 1 | 0.0000444% | 49.9999778% | 49.9999778% |
| 2 | 0.0000444% | 0% | 99.9999556% |
| 3 | 0.0000444% | 99.9999556% | 0% |
| 4 | 0.0000444% | 24.9999889% | 74.9999667% |
| 5 | 0.0000444% | 74.9999667% | 24.9999889% |

## 2. Executive summary

We ask Computors to cut Qearn's per-epoch funding to about 100k QU from 25,35B QU and to decide whether the released funding is burned, sent to the CCF (Computor Controlled Fund, which pays for development proposals), or split between the two.

## 3. Current state

- Emission is 225B QU per epoch after the second halving (epoch 227), with 77.5% of weekly emissions burned.
- Qearn lets users lock QU for up to 52 weeks. Rewards are paid on unlock, and early unlocking burns part of the reward.
- Qearn receives 12.25% of effective emission and the CCF about 8%.
- Qearn has paid 3.95T in rewards and 600B has been sent to exchanges in total, which shows that mostly its users are people that are willing to hold Qubic even without Qearn.

## 4. Problem statement

- Staker rewards don't add new utility to the network. CCF proposals do.
- Qearn burns much less than it receives, and its funding increases circulating supply.
- Qubic is under price pressure. Funded development builds long-term value and features that will drive the price up.
- Qearn if getting bigger funding than CCF which is used for development.

## 5. Proposed changes

- Qearn funding: Reduce to 0.0000444% of emission (100,000 / 225,000,000,000), about 100k QU. (Not reducing to 0 to avoid problems in some existing contracts)
- Released funding = current Qearn funding − 100k QU. Burned = released × burn %. To CCF = released × CCF %.

## 6. Economic impact

| Option | Effect |
|---|---|
| 0 | No change |
| 1 | Balanced: large burn and meaningful CCF income |
| 2 | Maximum CCF income, no extra burn |
| 3 | Maximum burn, no new CCF income |
| 4 | Mostly CCF (75%), smaller burn |
| 5 | Mostly burn (75%), smaller CCF income |

In all options except 0, less QU is paid out as rewards, which reduces new liquid supply, and stakers' rewards fall sharply.

## 7. Technical impact

- Existing locks (up to 52 weeks) remain untouched and keep running.
- Any change to the SupplyWatcher burn donation stays subject to Computor votes.
- By reducing funding to 100k QU we ensure that there are no implications with existing contracts.

## 8. Implementation plan

1. Computors vote on options 0 to 5. TODO: EP244
2. Core Tech implements the changes and launches them on main net.
