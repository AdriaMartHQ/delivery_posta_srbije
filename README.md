# Pošta Srbije Shipping for Odoo 19

Odoo delivery carrier integration with the [Pošta Srbije](https://www.posta.rs) WSP REST API.

Provides real-time shipping rate quotations based on actual parcel weight for domestic Serbia shipments.

## Features

- **Real-time postage quotation** via WSP transaction Id=11 (PostarinaPosiljke)
- **Separate test / production credentials** switched via the carrier's built-in Environment toggle
- **Configurable service type** (IdRukovanje) per delivery carrier record
- **ExtBrend / ExtMagacin** support for B2B branded shipments
- **Volume discount notes** surfaced as order warnings from API response

## Requirements

- Odoo 19.0 (Community or Enterprise)
- A Pošta Srbije B2B account with WSP API credentials
- Products must have a non-zero `weight` field (the API cannot quote zero-gram shipments)

## Installation

1. Clone or download this module into your Odoo addons path:

```bash
git clone https://github.com/AdriaMartHQ/delivery_posta_srbije.git /path/to/addons/delivery_posta_srbije
```

2. Update the module list and install:

```bash
odoo-bin -c /etc/odoo.conf -d your_db -u delivery_posta_srbije --stop-after-init
```

## Configuration

1. Go to **Settings > Inventory > Shipping Connectors**
2. Fill in your **Pošta Srbije** credentials (TEST and/or PROD)
3. Set **ExtBrend** and **ExtMagacin** as assigned by Pošta Srbije during onboarding
4. Create a new **Delivery Method** with provider type "Pošta Srbije"
5. Set the **IdRukovanje** (service code) per your agreement — default 58 matches the official docs

## API Endpoints

| Environment | Endpoint |
|-------------|----------|
| Test | `http://212.62.32.201/WspWebApi/transakcija` |
| Production | `https://api.posta.rs/transakcija` |

API documentation: https://www.posta.rs/wsp-help/pocetna.aspx

## Roadmap

- **Phase 2**: B2B manifest creation + label download (Id=73)
- **Phase 3**: Tracking sync (Id=63/64)

## License

[LGPL-3](LICENSE)
