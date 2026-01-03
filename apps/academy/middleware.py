from datetime import datetime
from django.shortcuts import redirect, render
from django.urls import reverse
from apps.ads.ads_auth.models import AdsProfile
from apps.ads.ads_auth.views import UpdateProfile
from apps.ads.ads_core.views import SetupWebsite,WebsiteExpired
from apps.ads.ads_core.models import RequestAnalytics, Website
from django.core.exceptions import ObjectDoesNotExist
from django.contrib import messages


class WebsiteStatus:
    def __init__(self, get_response):
        self.get_response = get_response

    def record_request(self,request):
        ignore_paths = ['media','admin','maintenance-mode','expired','ads','assets']
        for path in ignore_paths:
            if path in request.path:
                return
        todays_requests = RequestAnalytics.objects.get_or_create(date_added=datetime.now().date())[0]
        todays_requests.count+=1
        todays_requests.save()


    def __call__(self, request):
        self.record_request(request)
        response = self.get_response(request)
        website = Website.objects.first()
        ignore_url = ['media','admin','login','maintenance-mode','expired','assets']

        for url in ignore_url:
            if url in request.path:
                return response   

        if  'ads/' in request.path:
            if request.user.is_authenticated:         
                if 'update-profile' in request.path:
                    return response
                try:
                    profile = AdsProfile.objects.get(user=request.user)
                except ObjectDoesNotExist:
                    profile = False
                if not profile:
                    return redirect(f"{reverse('update_profile')}?go_to={request.path}")          
                if 'setup-website' in request.path:
                    return response

                if not website:
                    return redirect(f"{reverse('ads_setup_website')}?go_to={request.path}")    
                return response
            else:
                return redirect(f"{reverse('ads_login')}?go_to={request.path}") 
        if website:
            if website.is_expired:
                return redirect(f"{reverse('ads_expired')}?go_to={request.path}") 
            if website.maintenance_mode and not request.user.is_superuser:
                messages.error(request,"This website is currently being maintained. Try again later")        
                return redirect(f"{reverse('ads_maintenance_mode')}?go_to={request.path}")                         
            if not website.is_launched  and not request.user.is_superuser:
                messages.error(request,"This website has not been launched. Try again later")
                return redirect(f"{reverse('ads_maintenance_mode')}?go_to={request.path}")    
            return response            
        else:
            if not request.user.is_superuser:
                return redirect(f"{reverse('ads_maintenance_mode')}?go_to={request.path}") 
            return response


# class ProfileStatus:
#     def __init__(self, get_response):
#         self.get_response = get_response

#     def __call__(self, request):
#         response = self.get_response(request)
#         exlude_url = ['ads','media']

#         if request.user.first_name and request.user.last_name:
#             for url in exlude_url:
#                 if url in request.path:
#                     return response
#         else:


#         # elif website.status == 'inactive':
#         #     html = 'ads_app/website/expired.html'
#         #     return render(request, template_name= html, content_type='text/html', status=503)
