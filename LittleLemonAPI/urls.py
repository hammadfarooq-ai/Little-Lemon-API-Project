from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'categories', views.CategoryViewSet, basename='category')
router.register(r'menu-items', views.MenuItemViewSet, basename='menuitem')
router.register(r'cart/menu-items', views.CartViewSet, basename='cart')
router.register(r'orders', views.OrderViewSet, basename='order')

urlpatterns = [
    path('', include(router.urls)),
    path('groups/manager/users', views.manager_users, name='manager-users'),
    path('groups/manager/users/<int:userId>', views.manager_user_detail, name='manager-user-detail'),
    path('groups/delivery-crew/users', views.delivery_crew_users, name='delivery-crew-users'),
    path('groups/delivery-crew/users/<int:userId>', views.delivery_crew_user_detail, name='delivery-crew-user-detail'),
]

