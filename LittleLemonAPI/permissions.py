from rest_framework import permissions


class IsManager(permissions.BasePermission):
    """
    Custom permission to only allow managers to access.
    """
    def has_permission(self, request, view):
        return (
            request.user and
            request.user.is_authenticated and
            request.user.groups.filter(name='Manager').exists()
        )


class IsDeliveryCrew(permissions.BasePermission):
    """
    Custom permission to only allow delivery crew to access.
    """
    def has_permission(self, request, view):
        return (
            request.user and
            request.user.is_authenticated and
            request.user.groups.filter(name='Delivery Crew').exists()
        )


class IsCustomer(permissions.BasePermission):
    """
    Custom permission to only allow customers (non-manager, non-delivery-crew) to access.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        is_manager = request.user.groups.filter(name='Manager').exists()
        is_delivery_crew = request.user.groups.filter(name='Delivery Crew').exists()
        return not (is_manager or is_delivery_crew)

