def owned_by(queryset, user):
    """Only the user's own rows. Every query of user data goes through here (staff included)."""
    return queryset.filter(owner=user)
