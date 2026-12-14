from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils.text import slugify
from accounts.models import CustomerProfile, ExpertProfile, User
from core.models import Location, PlatformSetting
from services.models import Category, ExpertService, SolutionKeyword


class Command(BaseCommand):
    help = "Seed Sierra Leone locations, service categories, keywords, and demo accounts for My Expert"

    def handle(self, *args, **options):
        PlatformSetting.objects.get_or_create(
            id=1,
            defaults={
                "brand_name": "My Expert",
                "tagline": "Find an Expert. Solve It with Ease.",
                "currency_code": "NLe",
                "default_commission_percent": Decimal("10.00"),
                "support_phone": "+232 76 555 100",
                "support_whatsapp": "+232 76 555 100",
                "support_email": "support@myexpert.sl",
            },
        )

        sl_locations = [
            ("Freetown", "Lumley"),
            ("Freetown", "Aberdeen"),
            ("Freetown", "Wilkinson Road"),
            ("Freetown", "Congo Cross"),
            ("Freetown", "Central Freetown"),
            ("Freetown", "Kissy"),
            ("Freetown", "Wellington"),
            ("Freetown", "Allen Town"),
            ("Waterloo", "Waterloo Town"),
            ("Bo", "Bo City Center"),
            ("Kenema", "Kenema Town"),
            ("Makeni", "Makeni Town"),
        ]
        loc_objs = {}
        for city, area in sl_locations:
            obj, _ = Location.objects.get_or_create(city=city, area_name=area)
            loc_objs[area] = obj

        categories_data = [
            ("Electrical Services", "Electrical installation, wiring, sockets, and repairs.", ["socket", "electrical", "wiring", "breaker", "power", "light", "generator"]),
            ("Plumbing", "Pipe repairs, leaks, drainage, taps, and water systems.", ["pipe", "leaking", "leak", "plumbing", "sink", "toilet", "tap", "drain", "water"]),
            ("Carpentry", "Furniture, doors, roofing, locks, and woodwork.", ["door", "wood", "furniture", "roof", "cabinet", "carpenter", "lock"]),
            ("Painting", "Residential, office, and commercial interior/exterior painting.", ["paint", "painting", "wall", "repaint"]),
            ("AC & Electronics", "Air conditioners, refrigerators, TVs, and home appliances.", ["ac", "air conditioner", "fridge", "refrigerator", "freezer", "appliance", "cooling"]),
            ("Cleaning", "Home, office, post-construction, and commercial cleaning.", ["clean", "cleaning", "wash", "compound", "janitor"]),
            ("Automobile Services", "Vehicle diagnostics, engine repairs, brakes, and maintenance.", ["car", "engine", "vehicle", "mechanic", "brake", "tyre", "battery"]),
            ("ICT & Technology", "Computer repairs, networking, Wi-Fi setup, and IT support.", ["computer", "laptop", "network", "wifi", "printer", "software", "switching on"]),
            ("Construction", "Masonry, tiling, plastering, and building renovations.", ["tile", "tiling", "masonry", "brick", "wall", "renovation", "building"]),
            ("Gardening", "Landscaping, compound trimming, and garden maintenance.", ["garden", "grass", "compound", "landscaping", "trees"]),
            ("Security Services", "CCTV installation, guards, and access control.", ["cctv", "security", "camera", "guard", "alarm"]),
            ("Catering & Events", "Event catering, baking, and hospitality services.", ["catering", "food", "event", "cake", "cooking"]),
            ("Fashion & Tailoring", "Custom tailoring, alterations, and garment design.", ["tailor", "sewing", "dress", "suit", "alteration"]),
            ("Transportation & Delivery", "Local delivery, moving vans, and logistics support.", ["delivery", "transport", "moving", "van", "pickup"]),
        ]

        cat_objs = {}
        for name, desc, keywords in categories_data:
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={"slug": slugify(name), "description": desc},
            )
            cat_objs[name] = cat
            for kw in keywords:
                SolutionKeyword.objects.get_or_create(keyword=kw, category=cat)

        # Demo Admin
        admin_user, created = User.objects.get_or_create(
            email="admin@myexpert.sl",
            defaults={
                "username": "admin@myexpert.sl",
                "phone": "+23276000001",
                "whatsapp_number": "+23276000001",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
                "is_verified": True,
            },
        )
        if created:
            admin_user.set_password("Admin12345!")
            admin_user.save()

        # Demo Expert
        exp_user, created = User.objects.get_or_create(
            email="electrician@myexpert.sl",
            defaults={
                "username": "electrician@myexpert.sl",
                "phone": "+23276000002",
                "whatsapp_number": "+23276000002",
                "role": User.Role.EXPERT,
                "is_verified": True,
            },
        )
        if created:
            exp_user.set_password("Expert12345!")
            exp_user.save()

        exp_profile, _ = ExpertProfile.objects.get_or_create(
            user=exp_user,
            defaults={
                "full_name": "Mohamed Kamara",
                "professional_title": "Licensed Residential & Office Electrician",
                "bio": "8 years experience handling full house wiring, socket repairs, inverter setups, and fault diagnostics across Freetown.",
                "years_experience": 8,
                "location": loc_objs["Lumley"],
                "verification_status": ExpertProfile.VerificationStatus.VERIFIED,
                "is_featured": True,
                "rating_avg": Decimal("4.90"),
                "completed_jobs_count": 24,
            },
        )

        srv1, _ = ExpertService.objects.get_or_create(
            expert=exp_profile,
            title="Electrical Socket, Switch & Breaker Repair",
            defaults={
                "category": cat_objs["Electrical Services"],
                "description": "Fast troubleshooting and replacement of faulty sockets, distribution breakers, and short circuits.",
                "pricing_type": ExpertService.PricingType.STARTING_FROM,
                "base_price_nle": Decimal("250.00"),
            },
        )
        srv1.service_areas.set([loc_objs["Lumley"], loc_objs["Aberdeen"], loc_objs["Wilkinson Road"]])

        # Demo Plumber Expert
        plumb_user, created = User.objects.get_or_create(
            email="plumber@myexpert.sl",
            defaults={
                "username": "plumber@myexpert.sl",
                "phone": "+23276000004",
                "whatsapp_number": "+23276000004",
                "role": User.Role.EXPERT,
                "is_verified": True,
            },
        )
        if created:
            plumb_user.set_password("Expert12345!")
            plumb_user.save()

        plumb_profile, _ = ExpertProfile.objects.get_or_create(
            user=plumb_user,
            defaults={
                "full_name": "Aminata Sesay",
                "professional_title": "Master Plumber & Water System Technician",
                "bio": "Specialist in kitchen and bathroom leak repairs, overhead tank installations, and drainage clearing.",
                "years_experience": 6,
                "location": loc_objs["Congo Cross"],
                "verification_status": ExpertProfile.VerificationStatus.VERIFIED,
                "is_featured": True,
                "rating_avg": Decimal("4.85"),
                "completed_jobs_count": 19,
            },
        )

        srv2, _ = ExpertService.objects.get_or_create(
            expert=plumb_profile,
            title="Leaking Pipe, Tap & Sink Repair",
            defaults={
                "category": cat_objs["Plumbing"],
                "description": "Emergency leak sealing, PVC/PPR pipe replacement, and kitchen/bathroom fixture repairs.",
                "pricing_type": ExpertService.PricingType.STARTING_FROM,
                "base_price_nle": Decimal("200.00"),
            },
        )
        srv2.service_areas.set([loc_objs["Congo Cross"], loc_objs["Central Freetown"], loc_objs["Kissy"]])

        # Demo Customer
        cust_user, created = User.objects.get_or_create(
            email="customer@myexpert.sl",
            defaults={
                "username": "customer@myexpert.sl",
                "phone": "+23276000003",
                "whatsapp_number": "+23276000003",
                "role": User.Role.CUSTOMER,
                "is_verified": True,
            },
        )
        if created:
            cust_user.set_password("Customer12345!")
            cust_user.save()

        CustomerProfile.objects.get_or_create(
            user=cust_user,
            defaults={
                "full_name": "Ibrahim Koroma",
                "location": loc_objs["Lumley"],
                "street_address": "14 Beach Road, Lumley",
            },
        )

        self.stdout.write(self.style.SUCCESS("Seeded My Expert Sierra Leone data & demo accounts successfully."))
