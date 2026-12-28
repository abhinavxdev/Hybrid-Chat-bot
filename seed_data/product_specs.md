# Product Specifications & Support SLA Matrix

**Effective Date:** 2026-01-01  
**Reference Date:** 2026-12-28

## 1. Hardware & Product Catalog Specifications

### AeroPulse Smart Speaker (`SKU-AP-200`)
- **Category:** `electronics`
- **Weight:** 1,150 g
- **Water Resistance:** IPX6 splash-resistant (not suitable for full submersion)
- **Connectivity:** Wi-Fi 6, Bluetooth 5.3, AirPlay 2
- **Warranty:** 24 months limited manufacturer warranty

### NovaView 4K Webcam (`SKU-NV-400`)
- **Category:** `electronics`
- **Weight:** 420 g
- **Resolution:** 4K @ 30fps / 1080p @ 60fps, dual beamforming mics
- **Warranty:** 18 months limited manufacturer warranty

### Stratos ANC Headphones (`SKU-ST-900`)
- **Category:** `electronics`
- **Weight:** 310 g
- **Battery Life:** 38 hours (ANC on), 52 hours (ANC off)
- **Water Resistance:** IPX4 sweat-resistant
- **Warranty:** 24 months limited manufacturer warranty

### BreezeDesk HEPA Purifier (`SKU-BR-110`)
- **Category:** `home`
- **Weight:** 4,200 g
- **Coverage:** Up to 450 sq ft; H13 True HEPA filter
- **Warranty:** 36 months limited manufacturer warranty

### SyncCloud Pro Annual License (`SKU-SW-777`)
- **Category:** `software_license`
- **Weight:** Digital (N/A / `NULL`)
- **Support Term:** 12 months included with active subscription

## 2. Support Ticket First-Response SLA Targets

First-response SLA measures the elapsed time between `opened_ts` and `first_resp_ts` (or the current assessment timestamp `2026-12-28T12:00:00Z` if `first_resp_ts` is `NULL`).

| Priority | Standard / Plus Tier SLA | Enterprise Tier SLA (50% faster) |
| :--- | :--- | :--- |
| **P1** (Critical) | **2 hours** | **1 hour** |
| **P2** (High) | **8 hours** | **4 hours** |
| **P3** (Normal) | **24 hours** | **12 hours** |

### Escalation Rule
Any unresolved `P1` ticket that remains open longer than **4 hours** without resolution must be escalated to the On-Call Engineering Manager.
