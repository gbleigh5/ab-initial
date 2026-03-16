"""
URL configuration for agency_banking project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from agents.views import AgentOperationalAccountViewSet, AgentViewSet
from audit.views import AuditLogViewSet
from core.views import (
    home,
    ui_account_opening,
    ui_agents,
    ui_audit,
    ui_customers,
    ui_dashboard,
    ui_fees,
    ui_integrations,
    ui_login,
    ui_offline,
    ui_otp,
    ui_security_settings,
    ui_settings,
    ui_system_settings,
    ui_sms_settings,
    ui_transactions,
    user_profile,
)
from customers.views import AccountOpeningRequestViewSet, CustomerViewSet
from fees.views import FeeTransactionViewSet, TransactionFeeConfigViewSet
from offline.views import OfflineQueueItemViewSet
from integrations.views import (
    AccountValidationView,
    BalanceInquiryView,
    CustomerProfileView,
    CustomerSearchView,
)
from otp.views import OTPRequestView, OTPVerifyView
from transactions.views import TransactionViewSet

router = DefaultRouter()
router.register("agents", AgentViewSet, basename="agent")
router.register("agent-operational-accounts", AgentOperationalAccountViewSet, basename="agent-operational")
router.register("customers", CustomerViewSet, basename="customer")
router.register("account-opening-requests", AccountOpeningRequestViewSet, basename="account-opening")
router.register("transactions", TransactionViewSet, basename="transaction")
router.register("fee-configs", TransactionFeeConfigViewSet, basename="fee-config")
router.register("fee-transactions", FeeTransactionViewSet, basename="fee-transaction")
router.register("offline-items", OfflineQueueItemViewSet, basename="offline-item")
router.register("audit-logs", AuditLogViewSet, basename="audit-log")

urlpatterns = [
    path("", home, name="home"),
    path("ui/login/", ui_login, name="ui-login"),
    path("ui/", ui_dashboard, name="ui-dashboard"),
    path("ui/agents/", ui_agents, name="ui-agents"),
    path("ui/customers/", ui_customers, name="ui-customers"),
    path("ui/account-opening/", ui_account_opening, name="ui-account-opening"),
    path("ui/transactions/", ui_transactions, name="ui-transactions"),
    path("ui/fees/", ui_fees, name="ui-fees"),
    path("ui/offline/", ui_offline, name="ui-offline"),
    path("ui/audit/", ui_audit, name="ui-audit"),
    path("ui/otp/", ui_otp, name="ui-otp"),
    path("ui/integrations/", ui_integrations, name="ui-integrations"),
    path("ui/settings/", ui_settings, name="ui-settings"),
    path("ui/settings/sms/", ui_sms_settings, name="ui-sms-settings"),
    path("ui/settings/security/", ui_security_settings, name="ui-security-settings"),
    path("ui/settings/system/", ui_system_settings, name="ui-system-settings"),
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api/otp/request/", OTPRequestView.as_view(), name="otp-request"),
    path("api/otp/verify/", OTPVerifyView.as_view(), name="otp-verify"),
    path("api/integrations/account/validate/", AccountValidationView.as_view(), name="account-validate"),
    path("api/integrations/account/balance/", BalanceInquiryView.as_view(), name="balance-inquiry"),
    path("api/integrations/customers/search/", CustomerSearchView.as_view(), name="customer-search"),
    path("api/integrations/customers/profile/", CustomerProfileView.as_view(), name="customer-profile"),
    path("api/token/", TokenObtainPairView.as_view(), name="token-obtain"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("api/users/me/", user_profile, name="user-profile"),
]
