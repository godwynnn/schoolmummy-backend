
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from django.db import utils
from django.contrib import auth
from django.urls import reverse
from apps.ads.ads_auth.models import User
from django.template.loader import render_to_string
from django.shortcuts import get_object_or_404
from django.views.generic.edit import FormView
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.views import View
from django.views.generic.base import TemplateView
from django.http import HttpResponseRedirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.ads.ads_auth.views import  ProfileCheck
from apps.ads.ads_core.serializers import WebsiteSerializer
from apps.ads.ads_core.threads import EmailThread
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth import login, logout
from django.utils.crypto import get_random_string
from apps.ads.ads_pay.models import AdsPayments
from apps.ads.ads_pay.views import import_string
from .models import (HostingInvoice, Website)
from django.db.models import Q
from rest_framework.views import APIView, status
from rest_framework.response import Response


def get_redirect_url(request):
    return request.META['QUERY_STRING']


def contextObj(request):
    data = {}
    data['platform'] = 'ads'
    return data


class Dashboard( TemplateView):

    def get(self, request):

        context = contextObj(request)
        html = 'ads_core/website/details.html'           
        website =Website.objects.first()  
        hostinginvoices = HostingInvoice.objects.all()   
        context['website'] = website
        context['hostinginvoices'] = hostinginvoices

        context['title'] = f'{website.business_name} | Algoridm Digital Services'

        return render(request, html, context)


class WebsiteExpired(TemplateView):

    def get(self, request):

        website =Website.objects.first()  
        context = contextObj(request)
        if website.is_expired:
            html = 'ads_core/website/expired.html'           
            context['website'] = website
            context['title'] = f'{website.business_name} | Algoridm Digital Services'
            return render(request, html, context)
        else:
            return redirect(request.GET.get('go_to'))
    
class MaintenanceMode(TemplateView):

    def get(self, request):

        context = contextObj(request)
        html = 'ads_core/website/maintenance_mode.html'           
        context['title'] = f'Maintenance Mode | Algoridm Digital Services'
        return render(request, html, context)


class MyWebsites( TemplateView):

    def get(self, request):
        html = 'ads/softwarewebsites.html'
        context = contextObj(request)
        user = request.user

        try:
            context['title'] = 'SoftwareWebsites | Algoridm Digital Services'
        except AttributeError:
            pass
        softwarewebsites = SoftwareWebsites.objects.filter(user=user)
        context['softwarewebsites'] = softwarewebsites
        return render(request, html, context)


class MyServices( TemplateView):

    def get(self, request):
        html = 'ads/services.html'
        context = contextObj(request)
        user = request.user

        try:
            context['title'] = 'Services | Algoridm Digital Services'
        except AttributeError:
            pass
        services = SoftwareWebsites.objects.filter(user=user)
        context['services'] = services
        return render(request, html, context)


class WebsiteDetails( TemplateView):

    def website_details (self,request,website):
        
        context = contextObj(request)
        html = 'ads/website/details.html'
        try:
            
            website =Websites.objects.get(website = website)
            services =WebsiteServiceDependencies.objects.filter(website= website)
            active_recharges = RechargeSubscriptions.objects.filter(is_active=True)
            recharges = RechargeSubscriptions.objects.filter(payment__is_paid=False or None)
            service_subscriptions = list(WebsiteServiceSubscriptions.objects.filter())
            active_service_subscriptions = list(filter(lambda x:x.is_active == True,service_subscriptions))
            unpaid_service_subscriptions = list(filter(lambda x:not x.payment or x.payment.is_paid == False,service_subscriptions))
            context['services'] = services        
            context['recharges'] = recharges        
            context['active_recharges'] = active_recharges      
            context['active_service_subscriptions'] = active_service_subscriptions       
            context['unpaid_service_subscriptions'] = unpaid_service_subscriptions       
            context['website'] = website
        except ObjectDoesNotExist:
            messages.error(request,  "Website not found")
            return redirect('ads_dashboard')
        context['title'] = f'{website.website.title} | Algoridm Digital Services'

        return render(request, html, context)




    def get(self, request, website_id=None):
        html = 'ads/website_details.html'
        context = contextObj(request)
        user = request.user
        website = Website.objects.first()
        return render(request, html, context)


class SetupWebsite( TemplateView):

    def get(self, request):
        html = 'ads_core/website/setup_website.html'
        context = contextObj(request)
        try:
            context['title'] = 'Setup website | Algoridm Digital Services'
        except AttributeError:
            pass

        return render(request, html, context)


    def post(self,request):
        website = WebsiteSerializer(data = request.POST)
        user = request.user
        if not website.is_valid(raise_exception=True): 
            messages.error(request, message='Error! Invalid details')
            return redirect('ads_setup_website')
        website = website.save(user=user)
        messages.success(request, message='Website setup completed')
        return redirect('ads_dashboard')

        

class MilestonePayment( TemplateView):

    def get(self, request, milestone_id=None):
        context = contextObj(request)
        user = request.user
        try:
            milestone = Milestones.objects.get(id=milestone_id)
            if milestone.payment:
                payment = milestone.payment
            else:
                payment = Payments.objects.create(
                    user=user, purpose=f'{milestone.website.title} - Milestone {milestone.index}', amount=milestone.amount)
                milestone.payment = payment
                milestone.save()
        except ObjectDoesNotExist:
            messages.error(request, message='Error! Milestone does not exist')
            return redirect('ads_dashboard')
        return redirect(f"/pay/make-payment/{payment.payment_id}"+f"?redirect_url="+redirect('website_details',
                                                                                             website_id=milestone.website.id).url)


class AddonPayment( TemplateView):

    def get(self, request, addon_id=None,website_id=None):
        context = contextObj(request)
        user = request.user
        try:
            website = SoftwareWebsites.objects.get(website_id = website_id)
            addon = Addons.objects.get(id=addon_id)
            addonpayments = AddonSubscriptions.objects.filter(
                addon=addon, payment__is_paid=False)
            addonpayments.delete()
            payment = Payments.objects.create(
                user=user, purpose=f'{addon.name} - {website.title}', amount=addon.amount)
            addonpayment = AddonSubscriptions.objects.create(
                addon=addon, payment=payment)
        except ObjectDoesNotExist:
            messages.error(request, message='Error! Addon does not exist')
            return redirect('ads_dashboard')
        return redirect(f"/pay/make-payment/{payment.payment_id}"+f"?redirect_url="+redirect('website_details',
                                                                                             website_id=website.website_id).url)


class ServicePayment( TemplateView):

    def website_service_payment(self,request):
        user = request.user
        website_id = request.GET.get('website_id')
        subscription_id = request.GET.get('subscription_id')
        try:
            website = Websites.objects.get(website_id = website_id)
            subscription = WebsiteServiceSubscriptions.objects.get(id=subscription_id)
            service_obj = str(subscription.__class__._meta.model).split("'")[1]
            payment,created = Payments.objects.get_or_create(
                is_paid=False,is_deleted=False, service_obj=service_obj,
                user=user, purpose=f'{subscription.service.name} - {website.title}', amount=subscription.service.amount)  
            subscription.payment=payment
            subscription.save()
            return payment,website
        except ObjectDoesNotExist:
            messages.error(request, message='Error! Invalid data')
            return redirect('ads_dashboard')


    def recharge_website(self,request):
        website_id = request.GET.get('website_id')
        re_id = request.GET.get('re_id')
        try:
            website = Websites.objects.get(website_id = website_id)
            subscription = RechargeSubscriptions.objects.get(id = re_id)
            service_obj = str(subscription.__class__._meta.model).split("'")[1]
            Payments.objects.filter(
            user=website.user, purpose=f'{website.title} - Recharge', amount=subscription.amount).delete()
            payment = Payments.objects.create(service_obj=service_obj,
            user=website.user, purpose=f'{website.title} - Recharge', amount=subscription.amount)
            subscription.payment = payment
            subscription.save()
            return payment,website

        except ObjectDoesNotExist:
            messages.error(request, message='Error! Invalid data')
            return redirect('ads_dashboard')


    def get(self, request):
        category = request.GET.get('category')
        action = request.GET.get('action')
        if category == 'website' and action == 'service':
            payment,website = self.website_service_payment(request)
        elif category == 'website' and action == 'recharge':
            payment_data = self.recharge_website(request)
            payment,website = payment_data
        return redirect(redirect('make_payment',pay_id=payment.payment_id).url+f"?redirect_url="+redirect('ads_dashboard').url)
                       

class WebsiteStatus(APIView):

    def get(self, request):
        website_id = request.GET.get('website_id')
        print(website_id)
        try:
            website = SoftwareWebsites.objects.get(website_id=website_id)
            addons = Addons.objects.filter(is_recuring=True, is_expired=False)
        except ObjectDoesNotExist:
            addons = ''
        data = {}
        if addons:
            data['status'] = 'active'
        else:
            data['status'] = 'expired'
        return Response(data=data)
