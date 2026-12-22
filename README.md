<div align="center">

<img src="assets/logo.png" alt="Petpal Logo" width="132" />

# Petpal

**Modern pet care, veterinary booking, AI breed detection, and supplies — unified in one place.**

<p>
  <img src="https://img.shields.io/badge/Python-3.x-111827?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Django-Web%20Framework-111827?style=flat-square&logo=django&logoColor=white" alt="Django" />
  <img src="https://img.shields.io/badge/Database-SQLite-111827?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite" />
  <img src="https://img.shields.io/badge/UI-Bootstrap%205%20%7C%20SF%20Pro-111827?style=flat-square&logo=bootstrap&logoColor=white" alt="Bootstrap 5" />
  <img src="https://img.shields.io/badge/ML-EfficientNet--B0-111827?style=flat-square&logo=pytorch&logoColor=white" alt="EfficientNet-B0" />
</p>

<p>
  <a href="#overview">Overview</a> &nbsp;·&nbsp;
  <a href="#core-modules">Modules</a> &nbsp;·&nbsp;
  <a href="#highlights">AI &amp; Store</a> &nbsp;·&nbsp;
  <a href="#roadmap">Roadmap</a> &nbsp;·&nbsp;
  <a href="#project-structure">Structure</a> &nbsp;·&nbsp;
  <a href="#tech-stack">Tech Stack</a>
</p>

</div>

---

## Overview

**Petpal** is a full-stack pet management web application built with **Python (Django)** and **SQLite**. Designed around an **Apple-inspired visual language** — featuring SF Pro typography, **Light & Dark mode**, and subtle **glassmorphism** surfaces — it connects pet owners, veterinarians, and administrators through a single cohesive workflow.

> **Status:** Initial repository setup. Application modules and ML pipelines are built incrementally on top of this layout.

---

## Core Modules

| Module | Role | Key Capabilities |
| :--- | :--- | :--- |
| **User** | Pet Owner | Account registration & login, multi-pet profiles (dogs & cats), photo upload for breed detection, vaccination schedules & reminders, consultation/vaccination booking, supplies ordering, billing history. |
| **Doctor** | Veterinarian | Schedule & time-slot setup, daily appointment queues, pet health & breed inspection, vaccine administration logging, digital prescriptions. |
| **Admin** | Platform Manager | User & doctor approvals, vaccine catalog & pricing, pet food & supplies inventory control, booking & order status tracking, transaction logs. |
| **Booking** | Engine & Billing | Conflict-checked veterinary slot booking, pet supply cart & order processing, live stock deduction, itemized billing & receipts. |

---

## Highlights

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>AI/ML Breed Detector</h3>
      <p>Automated dog &amp; cat breed classification powered by <strong>EfficientNet-B0</strong> transfer learning trained on the <strong>Oxford-IIIT Pet Dataset</strong>.</p>
      <ul>
        <li>Upload a photo directly from a pet profile</li>
        <li>Predicts dog &amp; cat breeds with confidence scores</li>
        <li>Stored alongside each pet's health record</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h3>Pet Food &amp; Supplies Store</h3>
      <p>Built-in storefront for everyday pet essentials, integrated directly with checkout, inventory, and itemized billing.</p>
      <ul>
        <li>Browse food, treats, toys, and grooming items</li>
        <li>Cart management &amp; live stock deduction</li>
        <li>Order tracking with unified transaction receipts</li>
      </ul>
    </td>
  </tr>
</table>

---

## Design Language

- **Typography:** Apple-inspired **SF Pro** stack with crisp hierarchy and generous whitespace
- **Theme Support:** Seamless **Light & Dark mode** across dashboards, forms, and storefront views
- **Surface Style:** Translucent **glassmorphism** cards paired with **Bootstrap 5** responsive grids

---

## Roadmap

- [x] Repository setup, `.gitignore`, logo asset, and documentation
- [ ] **Core Modules:** User, Doctor, Admin, and Booking
- [ ] **Pet Food & Supplies Store:** Catalog, cart, live stock deduction, and billing
- [ ] **AI/ML Breed Detector:** `EfficientNet-B0` training & Django integration
- [ ] **Post-Core Enhancements** *(deferred until core modules are complete)*:
  - **QR-Coded Emergency Pet Passport** — generated QR code linking to a public emergency card
  - **Pre-Visit Symptom Chips / Doctor Brief** — structured quick-select symptoms shared ahead of appointments

---

## Project Structure

```text
petpal/
├── manage.py              # Django CLI entry point
├── petpal_config/         # Project settings, URLs, WSGI/ASGI
├── accounts/              # Authentication & role management
├── pets/                  # Multi-pet profiles & vaccination records
├── ml_detector/           # EfficientNet-B0 dog & cat breed detection
├── doctors/               # Veterinarian schedules, queues & prescriptions
├── bookings/              # Conflict-checked slots & itemized billing
├── store/                 # Pet food & supplies catalog, cart & orders
├── templates/             # Light/Dark glassmorphism UI templates
└── media/                 # Uploaded pet photos & assets (git-ignored)
```

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python, Django |
| **Database** | SQLite |
| **Frontend** | Bootstrap 5, SF Pro typography, Light/Dark mode, Glassmorphism |
| **AI / ML** | EfficientNet-B0 (transfer learning), Oxford-IIIT Pet Dataset |
| **Planned Add-ons** | `qrcode` (for post-core Emergency Pet Passport) |
