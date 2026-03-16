from rest_framework import status, views
from rest_framework.response import Response

from otp.gateway import send_otp_sms
from otp.models import OTPTransaction
from otp.serializers import OTPRequestSerializer, OTPTransactionSerializer, OTPVerifySerializer
from otp.services import create_otp, verify_otp


class OTPRequestView(views.APIView):
    def post(self, request):
        serializer = OTPRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        otp, code = create_otp(
            phone_number=serializer.validated_data["phone_number"],
            purpose=serializer.validated_data["purpose"],
        )
        send_otp_sms(otp.phone_number, f"Your OTP is {code}")
        return Response(OTPTransactionSerializer(otp).data, status=status.HTTP_201_CREATED)


class OTPVerifyView(views.APIView):
    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            otp = OTPTransaction.objects.get(reference=serializer.validated_data["reference"])
        except OTPTransaction.DoesNotExist:
            return Response({"detail": "OTP not found"}, status=status.HTTP_404_NOT_FOUND)
        if not verify_otp(otp, serializer.validated_data["code"]):
            return Response({"detail": "Invalid or expired OTP"}, status=status.HTTP_400_BAD_REQUEST)
        return Response(OTPTransactionSerializer(otp).data)
