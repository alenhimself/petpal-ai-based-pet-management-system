# Petpal — Pet Management System

Pet management web application built with **Python (Django)**, **SQLite**, **Bootstrap 5 / Apple-inspired UI** (SF Pro typography, Light/Dark mode, and glassmorphism), a **Pet Food & Supplies Store**, and an **AI/ML Dog & Cat Breed Detector** (`EfficientNet-B0` transfer learning on the Oxford-IIIT Pet Dataset).

## Core Modules

- **User (Pet Owner):** Registration/login, multi-pet profiles (dogs & cats), photo upload for breed detection, vaccination schedules/reminders, consultation & vaccination booking, pet food & supplies ordering, billing history.
- **Doctor (Veterinarian):** Schedule & time-slot setup, daily appointment queues, pet health/breed inspection, vaccine administration logging, digital prescriptions.
- **Admin:** User & doctor approval/management, vaccine catalog & pricing, pet food & supplies inventory management, booking/order status tracking, transaction logs.
- **Booking:** Conflict-checked veterinary slot booking, pet supply cart & order processing, live stock deduction, itemized billing & receipts.

## Pet Food & Supplies Store

- Browse and order pet food, treats, toys, grooming items, and everyday supplies.
- Integrated shopping cart, live inventory deduction, order status tracking, and itemized billing receipts.

## AI/ML Breed Detector

- Dog & cat breed classification using **EfficientNet-B0** transfer learning trained on the **Oxford-IIIT Pet Dataset**.
- Integrated with pet profile photo uploads to identify breeds automatically.

## Planned Scope & Future Enhancements (Post-Core)

- **Deferred until after core modules:** QR-Coded Emergency Pet Passport (`qrcode` + public emergency view) and Pre-Visit Symptom Chips / Doctor Brief.

## Project Structure

```text
petpal/
├── manage.py
├── petpal_config/
├── accounts/
├── pets/
├── ml_detector/
├── doctors/
├── bookings/
├── store/
├── templates/
└── media/
```
