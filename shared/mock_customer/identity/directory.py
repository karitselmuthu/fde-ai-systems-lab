from __future__ import annotations

from shared.contracts.knowledge import UserIdentity

_DEFAULT_IDENTITIES: list[UserIdentity] = [
    UserIdentity(
        user_id="nurse.maya",
        email="maya.chen@saintclare.org",
        display_name="Maya Chen, RN",
        tenant_id="saint-clare-health",
        role="nurse",
        department="Inpatient Nursing",
        allowed_acl_groups=["all_staff", "clinical", "nurse"],
    ),
    UserIdentity(
        user_id="dr.patel",
        email="arjun.patel@saintclare.org",
        display_name="Dr. Arjun Patel",
        tenant_id="saint-clare-health",
        role="physician",
        department="Hospital Medicine",
        allowed_acl_groups=["all_staff", "clinical", "physician"],
    ),
    UserIdentity(
        user_id="compliance.elena",
        email="elena.vasquez@saintclare.org",
        display_name="Elena Vasquez",
        tenant_id="saint-clare-health",
        role="compliance_officer",
        department="Privacy & Risk Compliance",
        allowed_acl_groups=[
            "all_staff",
            "clinical",
            "billing",
            "compliance",
            "compliance_only",
        ],
    ),
    UserIdentity(
        user_id="billing.sam",
        email="samira.osei@saintclare.org",
        display_name="Samira Osei",
        tenant_id="saint-clare-health",
        role="billing_specialist",
        department="Revenue Cycle & Prior Auth",
        allowed_acl_groups=["all_staff", "billing"],
    ),
    UserIdentity(
        user_id="desk.alex",
        email="alex.rivera@saintclare.org",
        display_name="Alex Rivera",
        tenant_id="saint-clare-health",
        role="front_desk",
        department="Patient Access",
        allowed_acl_groups=["all_staff"],
    ),
    UserIdentity(
        user_id="adjuster.jordan",
        email="jordan.alvarez@northwindmutual.com",
        display_name="Jordan Alvarez",
        tenant_id="northwind-mutual",
        role="claims_coordinator",
        department="Claims Intake",
        allowed_acl_groups=["all_staff"],
    ),
]


class IdentityDirectory:
    """Simulated enterprise identity provider enforcing tenant boundaries."""

    def __init__(self, identities: list[UserIdentity] | None = None) -> None:
        source = identities if identities is not None else _DEFAULT_IDENTITIES
        self._users: dict[str, UserIdentity] = {user.user_id: user for user in source}
        self._by_email: dict[str, UserIdentity] = {
            user.email.strip().lower(): user for user in source if user.email.strip()
        }

    def resolve(self, *, user_id: str, tenant_id: str) -> UserIdentity:
        user = self._users.get(user_id)
        if user is None:
            raise KeyError(f"Unknown user_id '{user_id}'")
        if user.tenant_id != tenant_id:
            raise PermissionError(f"User '{user_id}' does not belong to tenant '{tenant_id}'")
        return user

    def resolve_verified_principal(
        self,
        *,
        verified_email: str,
        tenant_id: str,
        claimed_user_id: str | None = None,
    ) -> UserIdentity:
        """Map a gateway/IAP-verified email to UserIdentity, blocking user_id spoofing."""
        normalized = verified_email.strip()
        if ":" in normalized:
            prefix, _, addr = normalized.partition(":")
            if prefix.lower() in {"accounts.google.com", "iap"}:
                normalized = addr.strip()
        normalized = normalized.lower()
        user = self._by_email.get(normalized)
        if user is None:
            raise PermissionError(f"Verified principal '{normalized}' is not provisioned")
        if user.tenant_id != tenant_id:
            raise PermissionError(f"Principal '{user.user_id}' cannot access tenant '{tenant_id}'")
        if claimed_user_id is not None and claimed_user_id != user.user_id:
            raise PermissionError(
                f"Verified principal '{user.user_id}' cannot spoof claimed user '{claimed_user_id}'"
            )
        return user

    def list_users(self, *, tenant_id: str) -> list[UserIdentity]:
        return [user for user in self._users.values() if user.tenant_id == tenant_id]
