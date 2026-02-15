# central/views_sync.py

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from rest_framework_simplejwt.authentication import JWTAuthentication
from .models import ClientSchool, LicenseSubscription, CentralUser
from django.utils import timezone

class SchoolSyncView(APIView):
    """
    Endpoint para sincronização de dados de escolas com a central.
    - Autenticado via JWT
    - Recebe dados da escola e dos alunos
    - Atualiza ou cria registros conforme necessário
    """

    authentication_classes = [JWTAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        data = request.data

        # Validação básica
        school_data = data.get("school")
        students_data = data.get("students", [])

        if not school_data or "name" not in school_data:
            return Response({"error": "Dados da escola inválidos"}, status=status.HTTP_400_BAD_REQUEST)

        # Atualiza ou cria escola
        school, created = ClientSchool.objects.update_or_create(
            nuit=school_data.get("nuit"),
            defaults={
                "name": school_data.get("name"),
                "province": school_data.get("province", ""),
                "district": school_data.get("district", ""),
                "contacts": school_data.get("contacts", ""),
                "status": "ACTIVE",
                "license_end": school_data.get("license_end", timezone.now())
            }
        )

        # Atualiza ou cria alunos
        synced_students = []
        for student in students_data:
            student_obj, _ = school.students.update_or_create(
                student_id=student.get("student_id"),
                defaults={
                    "first_name": student.get("first_name", ""),
                    "last_name": student.get("last_name", ""),
                    "email": student.get("email", ""),
                    "enrolled_date": student.get("enrolled_date", timezone.now())
                }
            )
            synced_students.append(student_obj.student_id)

        return Response({
            "message": "Sincronização concluída",
            "school": school.name,
            "created": created,
            "synced_students": synced_students
        }, status=status.HTTP_200_OK)

    def get(self, request, *args, **kwargs):
        """
        Endpoint de teste / status
        """
        return Response({"message": "SchoolSyncView ativo"}, status=status.HTTP_200_OK)
