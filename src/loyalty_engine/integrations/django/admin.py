"""Django admin configuration for loyalty engine."""

try:
    from django.contrib import admin
    from django.utils.html import format_html
    from django.utils import timezone

    DJANGO_AVAILABLE = True
except ImportError:
    DJANGO_AVAILABLE = False

if DJANGO_AVAILABLE:
    from .models import (
        CustomerModel,
        LoyaltyProgramModel,
        RedemptionModel,
        RewardModel,
        TierModel,
        TransactionModel,
    )

    @admin.register(LoyaltyProgramModel)
    class LoyaltyProgramAdmin(admin.ModelAdmin):
        list_display = [
            "name",
            "points_per_dollar",
            "is_active",
            "customer_count",
            "created_at",
        ]
        list_filter = ["is_active", "tier_reset_period", "created_at"]
        search_fields = ["name", "description"]
        readonly_fields = ["id", "created_at", "updated_at"]

        fieldsets = (
            (
                "Basic Information",
                {"fields": ("id", "name", "description", "is_active")},
            ),
            (
                "Points Configuration",
                {
                    "fields": (
                        "points_per_dollar",
                        "points_expiry_months",
                        "allow_negative_points",
                    )
                },
            ),
            ("Tier Settings", {"fields": ("tier_reset_period",)}),
            ("Metadata", {"fields": ("metadata",), "classes": ("collapse",)}),
            (
                "Timestamps",
                {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
            ),
        )

        def customer_count(self, obj):
            return obj.customers.count()

        customer_count.short_description = "Customers"

    @admin.register(TierModel)
    class TierAdmin(admin.ModelAdmin):
        list_display = [
            "name",
            "program",
            "points_required",
            "points_multiplier",
            "is_active",
            "customer_count",
        ]
        list_filter = ["program", "is_active", "created_at"]
        search_fields = ["name", "description", "program__name"]
        readonly_fields = ["id", "created_at"]

        fieldsets = (
            (
                "Basic Information",
                {"fields": ("id", "program", "name", "description", "is_active")},
            ),
            (
                "Requirements & Benefits",
                {"fields": ("points_required", "points_multiplier", "benefits")},
            ),
            ("Timestamps", {"fields": ("created_at",), "classes": ("collapse",)}),
        )

        def customer_count(self, obj):
            return obj.customers.count()

        customer_count.short_description = "Customers"

    @admin.register(RewardModel)
    class RewardAdmin(admin.ModelAdmin):
        list_display = [
            "name",
            "program",
            "reward_type",
            "points_cost",
            "usage_status",
            "is_active",
            "expires_at",
        ]
        list_filter = [
            "program",
            "reward_type",
            "is_active",
            "expires_at",
            "created_at",
        ]
        search_fields = ["name", "description", "program__name"]
        readonly_fields = ["id", "used_count", "created_at"]

        fieldsets = (
            (
                "Basic Information",
                {"fields": ("id", "program", "name", "description", "is_active")},
            ),
            (
                "Reward Configuration",
                {
                    "fields": (
                        "reward_type",
                        "points_cost",
                        "value",
                        "expires_at",
                        "usage_limit",
                        "used_count",
                    )
                },
            ),
            ("Metadata", {"fields": ("metadata",), "classes": ("collapse",)}),
            ("Timestamps", {"fields": ("created_at",), "classes": ("collapse",)}),
        )

        def usage_status(self, obj):
            if obj.usage_limit:
                percentage = (obj.used_count / obj.usage_limit) * 100
                color = (
                    "green"
                    if percentage < 50
                    else "orange" if percentage < 80 else "red"
                )
                return format_html(
                    '<span style="color: {};">{}/{} ({}%)</span>',
                    color,
                    obj.used_count,
                    obj.usage_limit,
                    int(percentage),
                )
            return f"{obj.used_count}/∞"

        usage_status.short_description = "Usage"

    @admin.register(CustomerModel)
    class CustomerAdmin(admin.ModelAdmin):
        list_display = [
            "display_name",
            "program",
            "current_points",
            "current_tier",
            "last_activity",
            "is_active",
        ]
        list_filter = [
            "program",
            "current_tier",
            "is_active",
            "joined_at",
            "last_activity",
        ]
        search_fields = ["email", "external_id", "user__email", "user__username"]
        readonly_fields = [
            "id",
            "lifetime_points",
            "expired_points",
            "tier_progress",
            "joined_at",
            "last_activity",
        ]

        fieldsets = (
            (
                "Basic Information",
                {
                    "fields": (
                        "id",
                        "program",
                        "user",
                        "email",
                        "external_id",
                        "is_active",
                    )
                },
            ),
            (
                "Points & Tier",
                {
                    "fields": (
                        "current_points",
                        "lifetime_points",
                        "pending_points",
                        "expired_points",
                        "current_tier",
                        "tier_progress",
                    )
                },
            ),
            ("Metadata", {"fields": ("metadata",), "classes": ("collapse",)}),
            (
                "Timestamps",
                {"fields": ("joined_at", "last_activity"), "classes": ("collapse",)},
            ),
        )

        def display_name(self, obj):
            if obj.user:
                return f"{obj.user.email} ({obj.user.username})"
            return obj.email or obj.external_id or obj.id

        display_name.short_description = "Customer"

    @admin.register(TransactionModel)
    class TransactionAdmin(admin.ModelAdmin):
        list_display = [
            "customer_display",
            "transaction_type",
            "points",
            "description_short",
            "created_at",
        ]
        list_filter = [
            "transaction_type",
            "customer__program",
            "created_at",
            "reward__reward_type",
        ]
        search_fields = [
            "customer__email",
            "customer__external_id",
            "description",
            "reference_id",
        ]
        readonly_fields = ["id", "created_at"]
        date_hierarchy = "created_at"

        fieldsets = (
            (
                "Basic Information",
                {"fields": ("id", "customer", "transaction_type", "points")},
            ),
            ("Details", {"fields": ("description", "reference_id", "reward")}),
            ("Metadata", {"fields": ("metadata",), "classes": ("collapse",)}),
            ("Timestamps", {"fields": ("created_at",), "classes": ("collapse",)}),
        )

        def customer_display(self, obj):
            return obj.customer.email or obj.customer.external_id or obj.customer.id

        customer_display.short_description = "Customer"

        def description_short(self, obj):
            if obj.description and len(obj.description) > 50:
                return obj.description[:50] + "..."
            return obj.description or "-"

        description_short.short_description = "Description"

    @admin.register(RedemptionModel)
    class RedemptionAdmin(admin.ModelAdmin):
        list_display = [
            "customer_display",
            "reward",
            "status",
            "created_at",
            "fulfilled_at",
            "expires_at",
        ]
        list_filter = [
            "status",
            "customer__program",
            "reward__reward_type",
            "created_at",
            "fulfilled_at",
            "expires_at",
        ]
        search_fields = ["customer__email", "customer__external_id", "reward__name"]
        readonly_fields = ["id", "transaction", "created_at", "updated_at"]
        date_hierarchy = "created_at"
        actions = ["mark_fulfilled", "mark_cancelled"]

        fieldsets = (
            (
                "Basic Information",
                {"fields": ("id", "customer", "reward", "transaction", "status")},
            ),
            ("Fulfillment", {"fields": ("fulfilled_at", "expires_at")}),
            ("Metadata", {"fields": ("metadata",), "classes": ("collapse",)}),
            (
                "Timestamps",
                {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
            ),
        )

        def customer_display(self, obj):
            return obj.customer.email or obj.customer.external_id or obj.customer.id

        customer_display.short_description = "Customer"

        def mark_fulfilled(self, request, queryset):
            updated = queryset.filter(status="pending").update(
                status="fulfilled", fulfilled_at=timezone.now()
            )
            self.message_user(request, f"{updated} redemptions marked as fulfilled.")

        mark_fulfilled.short_description = "Mark selected redemptions as fulfilled"

        def mark_cancelled(self, request, queryset):
            updated = queryset.filter(status="pending").update(status="cancelled")
            self.message_user(request, f"{updated} redemptions marked as cancelled.")

        mark_cancelled.short_description = "Mark selected redemptions as cancelled"

else:
    # Placeholder when Django is not available
    pass
