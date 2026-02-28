from django.core.exceptions import ObjectDoesNotExist
from rest_framework.permissions import IsAuthenticated, AllowAny
from apps.academy.models import MediaAsset, School
from apps.base.serializers import SchoolSerializer
from apps.classrooms.serializers import MediaAssetSerializer
from .models import *
from rest_framework.response import Response
from rest_framework.views import APIView, status
from django.apps import apps
from rest_framework.parsers import MultiPartParser, FormParser



class GenericMediaView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = (MultiPartParser, FormParser)

    def get_model_instance(self, model_name, object_id):
        try:
            model = next(
                (
                    m for m in apps.get_models()
                    if m.__name__.lower() == model_name.lower()
                ),
                None
            )

            if not model:
                raise ValueError(f"Model '{model_name}' not found.")

            return model.objects.get(id=object_id)

        except ObjectDoesNotExist:
            raise ValueError(f"{model_name} with id '{object_id}' does not exist.")

    def get_field(self, instance, field_name):
        if not hasattr(instance, field_name):
            raise ValueError(f"Field '{field_name}' does not exist on model.")

        return getattr(instance, field_name)

    def post(self, request):
        try:
            model_name = request.data["model"]
            object_id = request.data["object_id"]
            field_name = request.data["field"]

            instance = self.get_model_instance(model_name, object_id)
            field = self.get_field(instance, field_name)

            # Grab files dynamically, handle both single and multiple file uploads
            files = request.FILES.getlist(field_name)
            if not files:
                files = request.FILES.getlist(f"{field_name}[]")  # handle `media[]` style
            if not files:
                single_file = request.FILES.get(field_name)
                if single_file:
                    files = [single_file]

            if not files:
                raise ValueError("No files uploaded")

            new_assets = []

            for file in files:
                asset = MediaAsset.objects.create(
                    file=file,
                    user=request.user,
                    media_type=MediaAsset.MediaType.IMAGE,
                )

                # ManyToManyField
                if hasattr(field, "add"):
                    field.add(asset)

                # ForeignKey / OneToOneField
                else:
                    setattr(instance, field_name, asset)
                    instance.save()

                new_assets.append(asset)

            return Response(
                {
                    "status": "success",
                    "message": "Media uploaded successfully.",
                    "data": MediaAssetSerializer(new_assets, many=True).data,
                },
                status=status.HTTP_200_OK,
            )

        except ValueError as ve:
            print(ve)
            return Response(
                {"status": "error", "error": str(ve)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception as e:
            print(e)
            return Response(
                {"status": "error", "message": "Media upload failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def delete(self, request):
        try:
            model_name = request.data["model"]
            object_id = request.data["object_id"]
            field_name = request.data["field"]
            media_id = request.data["media_id"]

            instance = self.get_model_instance(model_name, object_id)
            field = self.get_field(instance, field_name)

            media = MediaAsset.objects.get(id=media_id)

            # ManyToManyField
            if hasattr(field, "remove"):
                if not field.filter(id=media.id).exists():
                    return Response(
                        {"status": "error", "message": "Media not linked to object."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                field.remove(media)

            # ForeignKey / OneToOneField
            else:
                if getattr(instance, field_name) != media:
                    return Response(
                        {"status": "error", "message": "Media not linked to object."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                setattr(instance, field_name, None)
                instance.save()

            media.delete()

            return Response(
                {"status": "success", "message": "Media deleted successfully."},
                status=status.HTTP_200_OK,
            )

        except ValueError as ve:
            return Response(
                {"status": "error", "message": str(ve)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception as e:
            print(e)
            return Response(
                {"status": "error", "message": "Media deletion failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        


from django.db.models import F, FloatField, ExpressionWrapper
from django.db.models.functions import ACos, Cos, Sin, Radians


class CloseSchools(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        try:
            lat = float(request.GET.get("lat"))
            lng = float(request.GET.get("lng"))
            limit = int(request.GET.get("limit", 20))
        except (TypeError, ValueError):
            return Response(
                {"status": "error", "message": "Invalid coordinates"},
                status=400
            )

        schools = (
            School.objects
            .exclude(latitude__in=[None, ""])
            .exclude(longitude__in=[None, ""])
            .annotate(
                distance=ExpressionWrapper(
                    6371 * ACos(
                        Cos(Radians(lat)) *
                        Cos(Radians(F('latitude'))) *
                        Cos(Radians(F('longitude')) - Radians(lng)) +
                        Sin(Radians(lat)) *
                        Sin(Radians(F('latitude')))
                    ),
                    output_field=FloatField()
                )
            )
            .order_by("distance")[:limit]
        )

        serializer = SchoolSerializer(schools, many=True)

        return Response({
            "status": "success",
            "schools": serializer.data
        })