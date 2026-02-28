# parents/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import *
from .serializers import *
from apps.authentication.models import Address
from apps.authentication.serializers import UserSerializer
from apps.academy.models import *
from apps.student.models import *
import random
from rest_framework import status
from apps.utils.email_sender import resend_sendmail
import threading
from apps.instructor.models import Contract

from apps.instructor.serializer import ContractSerializer



class ParentCreateChildView(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]

    def post(self, request):
        # print(request.data)
        parent = request.user
        sidn = f'{str(request.data.get('first_name')).strip()}{str(round(random.random() * 9999999999999999))[:10]}'.lower()
        password = str(round(random.random() * 9999999999999999))[:6]
        

        data = request.data.copy()
        print(data)
        data['email'] = f'{sidn}@schoolmummy.com'
        data['username'] = sidn
        data['is_active'] = True
        data['password'] = password
        serializer = UserSerializer(data=data)

        if not serializer.is_valid():
            return Response(
                {"status": "error", "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        child = serializer.save(
            # created_by_parent=True,
            # enrollment_status="parent_managed",
        )

        parent_child=ParentChild.objects.create(
            parent=parent,
            child=child,
            relationship="parent",
            is_primary=True,
            approved=True,
            password=password
        )
        if data['reside'] is not True:
            address=Address.objects.create(
                user=child,
                country=data['countryData'],
                state=data['stateData'],
                city=data['cityData'],
            )
        else:
            parent_address = getattr(parent, "user_address", None)
            address=Address.objects.create(
                user=child,
                country=parent_address.country,
                state=parent_address.state,
                city=parent_address.city,
                description=parent_address.description,
            )


        message = f"""<p>Hi {request.user.first_name} {request.user.last_name},<br> <br>
        <b>this is your child's {child.first_name} {child.last_name} password """ + str(password) + """ 
        please don't share this information</b></p>"""
        subject = 'SchoolMummy   - Account creation'
        threading.Thread(target=resend_sendmail, args=(
            subject, [request.user.email], message,)).start()

        return Response(
            {
                "status": "success",
                "message": "Child created successfully",
                "child_id": child.id,
                'data': ParentChildSerializer(parent_child).data
            }
        )
    

class AllAdmissionRequest(APIView):
    permission_classes = [IsAuthenticated]
    def get(self,request,id):
        
        try:
            req_status = request.GET.get("status")
            req_class = request.GET.get("class")
            admissions = AdmissionRequest.objects.filter(
                school__id=id
            )

            if req_status and req_status != "all":
                admissions = admissions.filter(status=req_status)

            if req_class and req_class != "all":
                admissions = admissions.filter(
                    school_class__name=str(req_class).strip()
                )

            admissions = admissions.order_by("-created_at")

            serializer = AdmissionRequestSerializer(admissions, many=True)
            return Response(
                {
                    "data": serializer.data,
                    "status": "success",
                },
                status=status.HTTP_200_OK,
            )
        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_200_OK)




class RequestChildAdmissionView(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]
    def post(self, request):
        parent = request.user
        try:
            data=request.data
            admission=[]
            
            # print(data)
            for child_id in data.get('children_id'):
                
                obj,created=AdmissionRequest.objects.get_or_create(
                            parent=parent,
                            child_id=child_id,
                            school_id=data.get('school'),
                            school_class=SchoolClass.objects.get(id=data.get('school_class'))
                        )
                # print(obj)
                admission.append(obj)
            
            return Response({
                'data':AdmissionRequestSerializer(admission,many=True).data,
                'status':'success',
                'message':'request submitted'
            })

            
                       
        except Exception as e:
            return Response(
                    {"status": "error",'message':f'error occured at {e}'},
                    status=status.HTTP_406_NOT_ACCEPTABLE,
                )
        

class ApproveAdmissionRequest(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]
    def put(self,request,id):
        try:
            admission_request=AdmissionRequest.objects.get(
                id=id
            )
            if  admission_request.status != 'approved':
                school,_=StudentSchoolProfile.objects.get_or_create(
                    user=admission_request.child,
                    school=admission_request.school,
                )

                school_class,_=StudentClassProfile.objects.get_or_create(
                    user=admission_request.child,
                    school_class=admission_request.school_class,
                    school=admission_request.school,
                )
                admission_request.approved=True
                admission_request.status='approved'
                admission_request.save()

                return Response({
                    'status':'success',
                    'message':'Student admission request approved',
                    'data':AdmissionRequestSerializer(admission_request).data
                },status=status.HTTP_201_CREATED)
            else:
                return Response({
                    'status':'error',
                    'message':'Student admission request already approved'
                },status=status.HTTP_200_OK)
        except AdmissionRequest.DoesNotExist:
            return Response(
                    {"status": "error",'message':'not found'},
                    status=status.HTTP_404_NOT_FOUND,
                )

class RejectAdmissionRequest(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]
    def put(self,request,id):
        try:
            admission_request=AdmissionRequest.objects.get(
                id=id
            )
            if  admission_request.status != 'rejected':
                try:
                    school_class=StudentClassProfile.objects.get(
                        user=admission_request.child,
                        school_class=admission_request.school_class
                    
                    )
                    school_class.delete()
                    admission_request.approved=False
                    admission_request.status='rejected'

                except SchoolClass.DoesNotExist:
                    
                    admission_request.approved=False
                    admission_request.status='rejected'
                admission_request.save()


                return Response({
                    'status':'success',
                    'message':'Student admission request Rejected',
                    'data':AdmissionRequestSerializer(admission_request).data
                },status=status.HTTP_201_CREATED)
            else:
                return Response({
                    'status':'error',
                    'message':'Student admission request already Rejected'
                },status=status.HTTP_200_OK)
        except AdmissionRequest.DoesNotExist:
            return Response(
                    {"status": "error",'message':'not found'},
                    status=status.HTTP_404_NOT_FOUND,
                )



class ParentChildrenView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        parent = request.user

        try:
            children = ParentChild.objects.filter(
                parent=parent,
                approved=True
            ).select_related("child")
            serializer= ParentChildSerializer(children,many=True).data
            children_reports=[]
            for data in serializer:
                # print(data)
                data['admission_status']=AdmissionRequestSerializer(
                                AdmissionRequest.objects.filter(child__id=data['child']['id']).first()).data
                
            for person in children:
                reports=Report.objects.filter(user=person.child).order_by('-generated_at')
                children_reports.append(ReportSerializer(reports,many=True).data)
            return Response({"status": "success", "data":serializer,
                             'children_reports':children_reports},status=status.HTTP_200_OK)
        except ParentChild.DoesNotExist:
            return Response(
                    {"status": "error",'message':'not found','data':[]},
                    status=status.HTTP_404_NOT_FOUND,
                )




class ParentChildDetailView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self,request,id):
        try:
            parent=request.user
            child = ParentChild.objects.get(
                parent=parent,
                id=id
            )
            serializer= ParentChildSerializer(child,many=False).data
            serializer['admission_status']=AdmissionRequestSerializer(
                                AdmissionRequest.objects.filter(child__id=serializer['child']['id']).first()).data
            return Response({"status": "success", "data":serializer})
        except ParentChild.DoesNotExist:
            return Response(
                    {"status": "error",'message':'not found','data':[]},
                    status=status.HTTP_404_NOT_FOUND,
                )






class RequestChildAccessView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        parent = request.user
        child_id = request.data.get("child_id")

        try:
            student_school = StudentSchoolProfile.objects.get(sidn=child_id)
        except StudentSchoolProfile.DoesNotExist:
            return Response(
                {"status": "error", "message": "Child not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        # try:
        #     # school = School.objects.get(slug=request.data.get('school'))
        #     school_class = SchoolClass.objects.get(id=request.data.get('school_class'))
        # except (SchoolClass.DoesNotExist):
        #     return Response(
        #         {"status": "error", "message": "Invalid school or class"},
        #         status=status.HTTP_400_BAD_REQUEST
        #     )

        try:
            access_request,_=ParentAccessRequest.objects.get_or_create(
                child=student_school.user,
                parent=parent,
                school=student_school.school,
                student_school=student_school,
                defaults={'reason': request.data.get('reason','')}
            )
            serializer = ParentAccessRequestSerializer(access_request).data
            
            if access_request.status in ['approved','rejected']:
                 return Response(
                {
                    "status": "success",
                    "message": f"request was {access_request.status}",
                    "data": serializer
                },
                status=status.HTTP_201_CREATED
                )
        
            
            return Response(
                {
                    "status": "success",
                    "message": "Access request submitted",
                    "data": serializer
                },
                status=status.HTTP_201_CREATED
                )
        except Exception as e:
            return Response(
                {
                    "status": "error",
                    "message": f"error occured at {e}",
                    
                },
                status=status.HTTP_400_BAD_REQUEST
            )



class AllParentChildAccessRequests(APIView):
    permission_classes = [IsAuthenticated]
    def get(self,request,id):
        
        try:
            req_status = request.GET.get("status")
            req_class = request.GET.get("class")
            access_requests = ParentAccessRequest.objects.filter(
                school__id=id
            )
            # print(access_requests)

            if req_status and req_status != "all":
                access_requests = access_requests.filter(status=req_status)

            if req_class and req_class != "all":
                access_requests = access_requests.filter(
                    student_school__school_class__name=str(req_class).strip()
                )

            access_requests = access_requests.order_by("-created_at")

            serializer = AdmissionRequestSerializer(access_requests, many=True)
            return Response(
                {
                    "data": serializer.data,
                    "status": "success",
                },
                status=status.HTTP_200_OK,
            )
        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)


class ApproveParentRequestView(APIView):
    def put(self,request,id):
        try:
            access_request=ParentAccessRequest.objects.get(
                id=id
            )
            if access_request.status == 'approved':
                return Response({
                    'data':ParentAccessRequestSerializer(access_request).data,
                    'status':'success',
                    'message':'Request already approved'
                },status=status.HTTP_200_OK)
            
            parent_child,_=ParentChild.objects.get_or_create(
                child=access_request.child,
                parent=access_request.parent,
                # school=access_request.school,
                # school_class=access_request.school_class,
                
            )
            parent_child.approved=True
            parent_child.save()
            access_request.status='approved'
            access_request.save()
            return Response({
                'data':ParentAccessRequestSerializer(access_request).data,
                'status':'success',
                'message':'Request  approved'
                },status=status.HTTP_200_OK)

        
        except ObjectDoesNotExist:
            return Response({
                'data':[],
                'status':'error',
                'message':'No data found'

            },status=status.HTTP_404_NOT_FOUND)
        




class RejectParentRequestView(APIView):
    def put(self,request,id):
        try:
            access_request=ParentAccessRequest.objects.get(
                id=id
            )
            if access_request.status == 'rejected':
                return Response({
                    'data':ParentAccessRequestSerializer(access_request).data,
                    'status':'success',
                    'message':'Request already Declined'
                },status=status.HTTP_200_OK)
            
            parent_child,_=ParentChild.objects.get_or_create(
                child=access_request.child,
                parent=access_request.parent,
                # school=access_request.school,
                # school_class=access_request.school_class,
                
            )
            parent_child.approved=False
            parent_child.save()
            access_request.status='rejected'
            access_request.save()
            return Response({
                'data':ParentAccessRequestSerializer(access_request).data,
                'status':'success',
                'message':'Request  Rejected'
                },status=status.HTTP_200_OK)

        
        except ObjectDoesNotExist:
            return Response({
                'data':[],
                'status':'error',
                'message':'No data found'

            },status=status.HTTP_404_NOT_FOUND)




class ParentsContractsView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request):
        try:
            service_status = request.GET.get("status")
            services=Contract.objects.filter(parent=request.user)
            if service_status != 'all':
                services=services.filter(status=service_status)
            services=services.order_by('-date_time_created')

            return Response({
                'data':ContractSerializer(services,many=True).data,
                'status':'success',

            },status=status.HTTP_200_OK)
                

        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)
       


class ParentContractDetailView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request,id):
        try:
            try:
                contract=Contract.objects.get(id=id,parent=request.user) #take note to check if contract is accepted,completed or cancelled on the client 
                serializer=ContractSerializer(contract,many=False).data
                # for invoice in serializer['invoices']:
                #     for c in invoice['co']
                return Response({
                    'data':serializer,
                    'status':'success',
                    # 'service_fee':settings.SERVICE_CHARGE
                },status=status.HTTP_200_OK)

            except ObjectDoesNotExist:
                return Response({
                    'data':[],
                    'status':'success',
                },status=status.HTTP_204_NO_CONTENT)
            
        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)
         

