# Title: Agentic Digital Twin for Forecast-Guided and Verified Disaster Recovery in 5G/6G Cellular Networks

## Group Information

1. Sabbir Hossain — 26-94030-1
2. Pritam Banik — 25-93822-2

## 1. Background and Motivation

Cellular networks are critical during disasters because emergency responders, public-warning systems, hospitals, and affected communities depend on continuous communication. However, base-station failures, backhaul disruption, power loss, user displacement, and sudden traffic surges can reduce coverage and overload the remaining infrastructure. Conventional recovery approaches are often reactive: a failure is detected, a predefined action is executed, and its effect is assessed afterward. This can be too slow for rapidly changing conditions and may transfer congestion or interference to otherwise healthy cells.

Recent research shows that Radio Access Network Digital Twins can predict network conditions and support closed-loop optimization [1]. Disaster-resilient cellular research has also proposed network-capacity measures and UAV-assisted compensation [2], while AI-based outage management has combined fault detection with reinforcement-learning-based recovery actions [3]. Building on these directions, this study proposes an **Agentic Digital Twin** that follows a forecast–simulate–act–verify–rollback cycle. Its purpose is to test candidate recovery actions in a synchronized digital representation before applying them to the network and to reverse an action when observed performance does not satisfy the recovery and safety criteria.

## 2. Research Problem and Objectives

The central research question is: **Can forecast-guided, digital-twin-verified agentic control restore critical cellular service faster and with fewer harmful actions than reactive or unverified recovery methods under compound disaster conditions?** The study focuses on a simulated 5G/6G radio access network; it does not assume access to private operator infrastructure or a large manually labelled dataset.

The specific objectives are to:

1. develop a telemetry-driven digital twin that remains synchronized with the simulated network state;
2. forecast near-future service degradation and emergency traffic demand from recent telemetry and contextual signals;
3. design a bounded recovery agent that generates only permitted actions and evaluates them through the digital twin;
4. verify the effect of each applied action and trigger rollback when recovery or safety conditions are not met; and
5. compare the complete framework with reactive, unverified, and component-removed baselines using repeated disaster scenarios.

## 3. Proposed Framework

The framework separates the **network under test** from its **digital twin**. The network under test will be implemented in a cellular-network simulator. The digital twin will be a separate, continuously updated predictive model that estimates short-horizon network outcomes under the current state and a candidate recovery action. This distinction is important because a static simulation alone is not sufficient to establish a digital-twin contribution.

![Figure 1. Proposed forecast–simulate–act–verify–rollback architecture.](architecture.svg)

*Figure 1. Proposed control cycle. Telemetry updates the forecast and digital-twin state; the bounded agent proposes actions; the twin and safety gate screen them before execution; post-action observations determine acceptance or rollback.*

## 4. Framework Components

### 4.1 Telemetry and State Synchronization

The telemetry layer will collect cell-level and user-level measurements at fixed decision intervals. Candidate features include RSRP, SINR, throughput, latency, packet loss, physical-resource-block utilization, connected-user count, handover failures, cell availability, backhaul condition, and backup-energy state. These measurements will form a recent state window and update the digital twin. Missing or delayed measurements will be explicitly represented so that the controller can avoid acting on apparently complete but stale state.

### 4.2 Forecasting Module

The forecasting module will estimate short-horizon service degradation and traffic demand. Initial models will include a persistence or moving-average baseline and a lightweight machine-learning model. Forecastable events must have observable precursors, such as increasing traffic, deteriorating backhaul quality, declining backup power, or an approaching simulated hazard. Completely random instantaneous failures will be handled reactively rather than being presented as predictable. Forecast accuracy and calibration will be evaluated separately from recovery performance.

### 4.3 Digital-Twin Surrogate

The twin will receive the current synchronized state, forecast context, and a candidate action. It will predict short-horizon outcomes such as critical-user availability, fifth-percentile throughput, interference, unaffected-user degradation, and simulated energy cost. During dataset generation, matched scenario configurations will be executed with different candidate actions so that the twin learns action-conditioned outcomes rather than only normal network behaviour. Its action-ranking accuracy will be evaluated in addition to ordinary prediction error.

### 4.4 Bounded Recovery Agent

The agent will operate through a constrained action schema rather than unrestricted text commands. Initial actions will include no action, reassociating eligible users, adjusting neighbouring-cell transmit power within a safe range, prioritizing emergency traffic, activating a predefined UAV or cell-on-wheels resource, and rolling back the most recent change. The agent will generate candidates, request twin predictions, and select the best feasible action according to the recovery objective. An LLM is not required for the initial controller; if later introduced, it will not bypass validation or directly execute network changes.

### 4.5 Safety Gate and Execution

Before execution, the safety gate will reject actions predicted to exceed energy limits, create excessive degradation for unaffected users, violate power or action-rate bounds, or provide no meaningful recovery benefit. Accepted actions will be applied to the simulator at the next decision epoch. Every decision will record the observed state, forecast, candidates, predicted outcomes, rejected actions, selected action, and constraint checks.

### 4.6 Post-Action Verification and Rollback

After an action is applied, the verification module will monitor the network for a fixed window. The action will be accepted only if critical-service recovery persists and safety limits remain satisfied. Otherwise, the system will restore the previous safe configuration when possible and record the reason for rollback. This component directly tests whether verification limits the damage caused by forecast error, twin error, or an unsuitable recovery decision.

## 5. Experimental Methodology

### 5.1 Simulation and Dataset Generation

The proposed implementation will use **ns-3 with 5G-LENA** as the primary simulator, with OMNeT++/Simu5G retained as a fallback if an essential interface cannot be implemented. The initial topology will contain multiple neighbouring cells, mobile users, normal and emergency traffic classes, and configurable backhaul and power states. The simulator will generate the primary dataset; therefore, no manual annotation or operator dataset is required for the minimum study.

Each complete scenario run—defined by its topology, workload, failure configuration, method, and random seed—will be treated as an independent experimental unit. Training, validation, and test partitions will be separated by complete runs rather than by randomly mixing time steps. Preprocessing and learned models will be fitted only on training runs. Final tests will include unseen seeds and at least one unseen failure or workload combination.

### 5.2 Disaster Scenarios and Recovery Actions

The minimum evaluation will include: (a) single base-station failure; (b) cascading base-station failures; (c) backhaul loss; (d) an emergency traffic surge with mobility; (e) failure under limited backup power; and (f) stress tests with delayed telemetry or deliberately inaccurate forecasts. Scenarios will include a warm-up interval, disruption time, recovery horizon, and explicit success criteria. The initial action set will remain limited to user reassociation, bounded power adjustment, emergency-traffic prioritization, UAV/cell-on-wheels activation, no-op, and rollback.

### 5.3 Comparison Methods

| Method | Description and purpose |
|---|---|
| No recovery | Measures the natural severity and duration of each disruption. |
| Reactive rules | Uses observed thresholds and fixed actions without forecasting or twin screening. |
| Unverified controller | Uses the same candidate actions but applies them without digital-twin evaluation. |
| Twin without forecasting | Screens actions after an observed failure but has no proactive forecast. |
| Forecast without twin | Uses forecast-guided action selection without counterfactual verification. |
| Full framework | Combines forecasting, twin screening, bounded execution, verification, and rollback. |

### 5.4 Experimental Protocol

A pilot will first measure simulator runtime, memory use, failure severity, and metric variability. The main protocol will then freeze scenario definitions, decision intervals, thresholds, model-selection rules, and the random-seed schedule. Methods will be paired on the same scenario configurations and seeds. Multiple independent runs and scenario-level confidence intervals will be reported. Crashed, excluded, and rerun cases will be retained with reasons rather than silently removed.

## 6. Evaluation Metrics

The primary metric will be **time to recovery**, defined as the elapsed simulated time between disruption and sustained restoration of the critical-user service target for a fixed verification window. Secondary metrics will include:

- critical-user service availability and the percentage of critical users meeting the service target;
- network capacity scalability, fifth-percentile throughput, latency, packet loss, and service-level violations;
- performance degradation experienced by users outside the directly affected area;
- invalid-action rate, rollback frequency, rollback success, and controller decision latency;
- forecast accuracy and calibration, digital-twin prediction error, and action-ranking accuracy; and
- recovery energy cost under the simulator’s documented energy model.

Energy conclusions will be limited to the simulated model and measurement boundary. The study will not claim measured physical energy savings or real-operator reliability without external validation.

## 7. Expected Contributions and Limitations

The expected contributions are: (1) an auditable agentic recovery architecture integrating forecasting, counterfactual twin evaluation, bounded execution, verification, and rollback; (2) a reproducible disaster-scenario and telemetry-generation pipeline for controlled cellular recovery experiments; and (3) an ablation-based evaluation identifying when forecast guidance, twin screening, and rollback provide useful recovery benefits.

The main limitation is that the initial evidence will be simulation-based. Results will support claims only for the tested simulator, scenarios, traffic models, and recovery actions. Real operator traces or a physical testbed would be required before claiming operational effectiveness. The proposed novelty also remains provisional until a focused full-text search confirms that the complete verified control cycle has not already been evaluated under equivalent cellular-disaster conditions.

## References

[1] Y. Huang, Y. Xie, Z. Chen, X. Xue, Q. Sun, N. Li, C.-L. I, and J. Qiao, “AI Empowered Modeling, Closed-Loop Optimization, and Field Trials of RAN Digital Twin,” *IEEE Network*, vol. 40, no. 1, pp. 154–164, 2026, published online Apr. 30, 2025. https://doi.org/10.1109/MNET.2025.3565716.

[2] M. Sheng, X. Chen, J. Liu, J. Li, and T. Q. S. Quek, “Toward Disaster-Resistant Cellular Communication Networks Based on Network Capacity Scalability,” *IEEE Transactions on Wireless Communications*, vol. 24, no. 6, pp. 5310–5322, 2025. https://doi.org/10.1109/TWC.2025.3546675.

[3] W. Raza, M. U. B. Farooq, A. Ijaz, M. Manalastas, and A. Imran, “AI-Powered Resilience: A Dual-Approach for Outage Management in Dense Cellular Networks,” *Computer Communications*, vol. 236, art. 108129, 2025. https://doi.org/10.1016/j.comcom.2025.108129.
