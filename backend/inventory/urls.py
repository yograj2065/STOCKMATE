from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register("categories", views.CategoryViewSet, basename="category")
router.register("products", views.ProductViewSet, basename="product")
router.register("customers", views.CustomerViewSet, basename="customer")
router.register("suppliers", views.SupplierViewSet, basename="supplier")
router.register("sales", views.SaleViewSet, basename="sale")
router.register("purchases", views.PurchaseViewSet, basename="purchase")
urlpatterns = [
    path("register/", views.RegisterBusinessView.as_view()),
    path("reports/inventory/", views.InventoryReportView.as_view()),
    path("reports/products/", views.ProductSalesReportView.as_view()),
    path("reports/export/<str:kind>/", views.ReportExportView.as_view()),
    path("login/", views.LoginView.as_view()),
    path("logout/", views.LogoutView.as_view()),
    path("me/", views.MeView.as_view()),
    path("business/", views.BusinessView.as_view()),
    path("dashboard/", views.DashboardView.as_view()),
    path("staff/", views.StaffView.as_view()),
    path("staff/<int:pk>/", views.StaffDetailView.as_view()),
    path("adjustments/", views.AdjustmentView.as_view()),
    path("movements/", views.MovementView.as_view()),
    path("activity/", views.ActivityView.as_view()),
    path("", include(router.urls)),
]
