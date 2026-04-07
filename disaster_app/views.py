import csv
import json
import io
import datetime
import urllib.request
import xml.etree.ElementTree as ET
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.conf import settings
from django.db.models import Q
from django.core.paginator import Paginator
from .models import (
    Alert,
    UserProfile,
    SubscriptionAlert,
    DisasterReport,
    Notification,
    OperationalPlan,
    ResourceRequest,
    EmergencyShelter,
    SosRequest,
)
from .forms import (
    LoginForm,
    RegisterForm,
    AlertForm,
    ReportForm,
    ProfileForm,
    SubscriptionForm,
    OperationalPlanForm,
    ResourceRequestForm,
    EmergencyShelterForm,
    SosRequestForm,
)
from .notification_service import create_new_alert_notifications
from .emails import send_system_test_email

DATA_DIR = settings.BASE_DIR / 'media' / 'disaster_data'

# ── GLOBAL API KEYS & URLS ────────────────────────────────────────────────────
NASA_FIRMS_KEY = getattr(settings, 'NASA_FIRMS_KEY', '6297c119b60d88f2164530f3fa11c1eb')
NASA_FIRMS_PRODUCT = getattr(settings, 'NASA_FIRMS_PRODUCT', 'MODIS_NRT')
# Global bbox: -180,-90,180,90 covers the entire planet.
NASA_FIRMS_BBOX = getattr(settings, 'NASA_FIRMS_BBOX', '-180,-90,180,90')
NASA_FIRMS_URL = (
    f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/"
    f"{NASA_FIRMS_KEY}/{NASA_FIRMS_PRODUCT}/{NASA_FIRMS_BBOX}/1"
)
USGS_EQ_URL        = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"
GDACS_FLOOD_URL    = "https://www.gdacs.org/xml/rss_fl.xml"
GDACS_CYCLONE_URL  = "https://www.gdacs.org/xml/rss_tc.xml"

PHASE_STYLE = {
    'prevention': '#00e676',
    'mitigation': '#00d4ff',
    'preparedness': '#ffc107',
    'response': '#ff3e3e',
}


def phase_snapshot():
    snapshots = []
    for phase, label in OperationalPlan.PHASE_CHOICES:
        plans = OperationalPlan.objects.filter(phase=phase)
        completed = plans.filter(status='completed').count()
        total = plans.count()
        snapshots.append({
            'key': phase,
            'label': label,
            'color': PHASE_STYLE[phase],
            'completed': completed,
            'total': total,
            'completion_rate': int((completed / total) * 100) if total else 0,
        })
    return snapshots


# ── OFFLINE REVERSE GEOCODER (lat/lon → global region) ───────────────────────
def region_from_latlon(lat, lon):
    lat, lon = float(lat), float(lon)
    if 29<=lat<=38 and 36<=lon<=48:   return "Iraq / Syria"
    if 24<=lat<=32 and 44<=lon<=56:   return "Saudi Arabia"
    if 22<=lat<=30 and 32<=lon<=44:   return "Red Sea / Yemen"
    if 25<=lat<=35 and 56<=lon<=66:   return "Iran / Pakistan Border"
    if 30<=lat<=42 and 26<=lon<=45:   return "Turkey / Levant"
    if 23<=lat<=30 and 50<=lon<=60:   return "Persian Gulf / UAE"
    if -35<=lat<=-22 and 16<=lon<=33: return "Southern Africa"
    if -22<=lat<=-10 and 24<=lon<=40: return "East Africa"
    if -10<=lat<=5 and 12<=lon<=30:   return "Central Africa / Congo Basin"
    if 5<=lat<=20 and -18<=lon<=15:   return "West Africa"
    if 20<=lat<=37 and -17<=lon<=12:  return "North Africa / Maghreb"
    if 5<=lat<=15 and 30<=lon<=50:    return "Horn of Africa / Ethiopia"
    if -25<=lat<=-10 and 12<=lon<=25: return "Angola / Zambia"
    if -10<=lat<=5 and -18<=lon<=12:  return "Gulf of Guinea Coast"
    if 18<=lat<=35 and 72<=lon<=90:   return "India / Bay of Bengal"
    if 8<=lat<=18 and 72<=lon<=88:    return "Southern India"
    if 35<=lat<=50 and 60<=lon<=90:   return "Central Asia / Kazakhstan"
    if 50<=lat<=62 and 60<=lon<=90:   return "Western Siberia, Russia"
    if 50<=lat<=62 and 90<=lon<=130:  return "Eastern Siberia, Russia"
    if 40<=lat<=55 and 85<=lon<=130:  return "Mongolia / Northeast China"
    if 20<=lat<=40 and 95<=lon<=125:  return "Southeast China / Indochina"
    if 30<=lat<=45 and 125<=lon<=145: return "Japan / Korean Peninsula"
    if -10<=lat<=20 and 95<=lon<=141: return "Southeast Asia / Indonesia"
    if 15<=lat<=30 and 95<=lon<=110:  return "Myanmar / Thailand / Laos"
    if 20<=lat<=35 and 110<=lon<=125: return "Southern China"
    if 40<=lat<=62 and 130<=lon<=145: return "Russian Far East"
    if 35<=lat<=47 and -10<=lon<=30:  return "Southern Europe / Mediterranean"
    if 47<=lat<=60 and -10<=lon<=30:  return "Western / Central Europe"
    if 47<=lat<=62 and 30<=lon<=60:   return "Eastern Europe / Russia"
    if 60<=lat<=72 and 15<=lon<=60:   return "Scandinavia / Northern Russia"
    if -40<=lat<=-10 and 110<=lon<=155: return "Australia"
    if -50<=lat<=-30 and 155<=lon<=180: return "New Zealand / South Pacific"
    if -10<=lat<=0 and 130<=lon<=155:   return "Papua New Guinea"
    if 48<=lat<=62 and -140<=lon<=-110: return "Western Canada / Alaska"
    if 48<=lat<=62 and -110<=lon<=-75:  return "Central Canada"
    if 30<=lat<=50 and -125<=lon<=-100: return "Western United States"
    if 30<=lat<=50 and -100<=lon<=-75:  return "Central / Eastern United States"
    if 25<=lat<=32 and -118<=lon<=-86:  return "Mexico"
    if 8<=lat<=25 and -92<=lon<=-76:    return "Central America"
    if 15<=lat<=25 and -90<=lon<=-60:   return "Caribbean"
    if -5<=lat<=10 and -80<=lon<=-50:   return "Northern South America / Amazon"
    if -20<=lat<=-5 and -75<=lon<=-40:  return "Brazil / Central South America"
    if -40<=lat<=-20 and -75<=lon<=-40: return "Southern South America"
    if -55<=lat<=-40 and -75<=lon<=-55: return "Patagonia / Chile"
    if lat>66:  return "Arctic Ocean"
    if lat<-60: return "Southern Ocean"
    if -60<=lat<=0 and -70<=lon<=20:  return "South Atlantic Ocean"
    if 0<=lat<=60 and -100<=lon<=-10: return "North Atlantic Ocean"
    if 0<=lat<=60 and (lon>=140 or lon<=-100): return "North Pacific Ocean"
    if -60<=lat<=0 and (lon>=145 or lon<=-70): return "South Pacific Ocean"
    if -60<=lat<=30 and 20<=lon<=110: return "Indian Ocean"
    return f"Region ({lat:.1f}°, {lon:.1f}°)"


# ── CSV LOADER ────────────────────────────────────────────────────────────────
def load_csv(filename, limit=5000):
    path = DATA_DIR / filename
    rows = []
    if not path.exists():
        return rows
    try:
        with open(path, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                if i >= limit: break
                rows.append(row)
    except Exception:
        pass
    return rows

# ── LIVE FETCHERS (with CSV fallback) ────────────────────────────────────────

def fetch_live_wildfires():
    """NASA FIRMS MODIS NRT — Global bbox -180,-90,180,90"""
    try:
        req = urllib.request.Request(NASA_FIRMS_URL, headers={"User-Agent":"DisasterWatch/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
        reader = csv.DictReader(io.StringIO(raw))
        rows = []
        for row in reader:
            try:
                lat = float(row["latitude"]); lon = float(row["longitude"])
                br = float(row.get("brightness", 300))
                risk = "High" if br>=370 else "Medium" if br>=330 else "Nominal"
                rows.append({
                    "latitude": str(lat), "longitude": str(lon),
                    "brightness": str(br), "intensity": str(br),
                    "frp": row.get("frp",""), "acq_date": row.get("acq_date",""),
                    "acq_time": row.get("acq_time",""), "satellite": row.get("satellite","MODIS"),
                    "instrument": row.get("instrument","MODIS"), "confidence": row.get("confidence",""),
                    "version": row.get("version",""), "bright_t31": row.get("bright_t31",""),
                    "daynight": row.get("daynight",""), "scan": row.get("scan",""), "track": row.get("track",""),
                    "time": f"{row.get('acq_date','')} 00:00:00",
                    "date": row.get("acq_date",""),
                    "place": region_from_latlon(lat, lon),
                    "risk_level": risk,
                })
            except (ValueError, KeyError): continue
        if rows: return rows, "live"
    except Exception: pass
    return load_csv("final_wildfire_data.csv"), "cached"

def fetch_live_earthquakes():
    """USGS GeoJSON feed — Global, all magnitudes, last 24h"""
    try:
        req = urllib.request.Request(USGS_EQ_URL, headers={"User-Agent":"DisasterWatch/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        rows = []
        for f in data.get("features", []):
            props = f["properties"]; coords = f["geometry"]["coordinates"]
            try:
                mag = float(props.get("mag") or 0)
                lat, lon, depth = coords[1], coords[0], coords[2] if len(coords)>2 else 0
                risk = "High" if mag>=5.0 else "Medium" if mag>=3.0 else "Low"
                ts = props.get("time", 0)
                time_str = datetime.datetime.utcfromtimestamp(ts/1000).strftime("%Y-%m-%d %H:%M:%S") if ts else ""
                rows.append({
                    "magnitude": str(round(mag,2)),
                    "place": props.get("place") or region_from_latlon(lat, lon),
                    "time": time_str, "longitude": str(lon),
                    "latitude": str(lat), "depth": str(round(float(depth),2)),
                    "risk_level": risk,
                })
            except (ValueError, KeyError, TypeError): continue
        if rows: return rows, "live"
    except Exception: pass
    return load_csv("final_earthquake_data.csv"), "cached"

def fetch_live_floods():
    """GDACS Global Flood Feed — Worldwide active flood events"""
    try:
        req = urllib.request.Request(GDACS_FLOOD_URL, headers={"User-Agent":"DisasterWatch/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        ns = {"gdacs":"http://www.gdacs.org","geo":"http://www.w3.org/2003/01/geo/wgs84_pos#","dc":"http://purl.org/dc/elements/1.1/"}
        rows = []
        for item in root.findall(".//item"):
            def gtext(tag, d=""):
                el = item.find(tag, ns)
                return el.text.strip() if el is not None and el.text else d
            lat_el = item.find("geo:lat", ns); lon_el = item.find("geo:long", ns)
            lat = float(lat_el.text) if lat_el is not None and lat_el.text else 0.0
            lon = float(lon_el.text) if lon_el is not None and lon_el.text else 0.0
            alert = gtext("gdacs:alertlevel")
            risk = "High" if alert=="Red" else "Medium" if alert=="Orange" else "Low"
            rows.append({
                "station": gtext("title") or region_from_latlon(lat, lon),
                "latitude": str(lat), "longitude": str(lon),
                "water_level": gtext("gdacs:population","0"),
                "time": gtext("pubDate"), "risk_level": risk,
            })
        if rows: return rows, "live"
    except Exception: pass
    return load_csv("final_flood_data.csv"), "cached"

def fetch_live_cyclones():
    """GDACS Global Cyclone Feed — All active tropical storms worldwide"""
    try:
        req = urllib.request.Request(GDACS_CYCLONE_URL, headers={"User-Agent":"DisasterWatch/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        ns = {"gdacs":"http://www.gdacs.org","geo":"http://www.w3.org/2003/01/geo/wgs84_pos#","dc":"http://purl.org/dc/elements/1.1/"}
        rows = []
        for item in root.findall(".//item"):
            def gtext(tag, d=""):
                el = item.find(tag, ns)
                return el.text.strip() if el is not None and el.text else d
            lat_el = item.find("geo:lat", ns); lon_el = item.find("geo:long", ns)
            lat = float(lat_el.text) if lat_el is not None and lat_el.text else 0.0
            lon = float(lon_el.text) if lon_el is not None and lon_el.text else 0.0
            alert = gtext("gdacs:alertlevel")
            risk = "High" if alert=="Red" else "Medium" if alert=="Orange" else "Low"
            rows.append({
                "name": gtext("gdacs:eventname") or gtext("title") or "Unnamed",
                "wind_speed": gtext("gdacs:maxwind","0"),
                "pressure": gtext("gdacs:pressure","1010"),
                "latitude": str(lat), "longitude": str(lon),
                "time": gtext("pubDate"),
                "origin": region_from_latlon(lat, lon),
                "risk_level": risk,
            })
        if rows: return rows, "live"
    except Exception: pass
    return load_csv("final_cyclone_data.csv"), "cached"


# ── PUBLIC PAGES ──────────────────────────────────────────────────────────────
def home(request):
    eq_data,_ = fetch_live_earthquakes()
    fl_data,_ = fetch_live_floods()
    wf_data,_ = fetch_live_wildfires()
    cy_data,_ = fetch_live_cyclones()
    active_alerts = Alert.objects.filter(status='active').order_by('-created_at')[:5]
    return render(request, 'disaster_app/home.html', {
        'active_alerts': active_alerts,
        'phase_snapshot': phase_snapshot(),
        'resource_count': ResourceRequest.objects.exclude(status='fulfilled').count(),
        'shelter_count': EmergencyShelter.objects.filter(is_active=True).count(),
        'sos_open_count': SosRequest.objects.filter(status='open').count(),
        'stats': {'earthquakes':len(eq_data),'floods':len(fl_data),'wildfires':len(wf_data),'cyclones':len(cy_data),
                  'total_alerts':Alert.objects.count(),'active_alerts':Alert.objects.filter(status='active').count()},
    })

def alerts_public(request):
    alerts = Alert.objects.filter(is_public=True).order_by('-created_at')
    risk_filter = request.GET.get('risk',''); type_filter = request.GET.get('type','')
    if risk_filter: alerts = alerts.filter(risk_level=risk_filter)
    if type_filter: alerts = alerts.filter(disaster_type=type_filter)
    page_obj = Paginator(alerts,12).get_page(request.GET.get('page'))
    return render(request,'disaster_app/alerts_public.html',{'page_obj':page_obj,'risk_filter':risk_filter,'type_filter':type_filter})

def alert_detail_public(request, pk):
    """Public-facing alert detail — no login required."""
    alert = get_object_or_404(Alert, pk=pk, is_public=True)
    return render(request, 'disaster_app/alert_detail_public.html', {'alert': alert})

def prevention(request):
    tips={'earthquake':[('Structural Safety','Retrofit buildings to seismic standards. Secure furniture to walls.'),
                        ('Emergency Kit','Keep water, food, first aid, flashlight, radio for 72 hours.'),
                        ('Safe Zones','Identify safe spots: under sturdy tables, away from windows.'),
                        ('Evacuation Plan','Plan and practice family evacuation routes and meeting points.'),
                        ('Insurance','Obtain earthquake insurance and document valuables.')],
          'flood':[('Flood Barriers','Install flood gates and waterproofing for basements.'),
                   ('Drainage','Keep gutters clean; ensure proper drainage around property.'),
                   ('Elevated Storage','Store important documents and electronics above floor level.'),
                   ('Flood Maps','Know your flood zone on national flood risk maps.'),
                   ('Early Warning','Subscribe to global flood alerts and weather services.')],
          'wildfire':[('Defensible Space','Clear vegetation 30 feet around structures.'),
                      ('Fire-Resistant Materials','Use metal roofing and non-combustible siding.'),
                      ('Ember Guards','Install vents with fine mesh screens.'),
                      ('Evacuation Routes','Know multiple exit routes from your community.'),
                      ('Go Bag','Prepare a 72-hour emergency bag ready to go.')],
          'cyclone':[('Storm Shutters','Install hurricane shutters or plywood for windows.'),
                     ('Roof Straps','Secure roof with hurricane straps.'),
                     ('Trim Trees','Cut dead branches near your home.'),
                     ('Shelter Plan','Know your nearest cyclone shelter.'),
                     ('Communication','Keep battery-powered radio and out-of-area contact.')]}
    return render(request,'disaster_app/prevention.html',{
        'tips':tips,
        'plans': OperationalPlan.objects.filter(phase='prevention')[:6],
    })

def mitigation(request):
    strategies=[
        {'icon':'🏗️','title':'Infrastructure Hardening','desc':'Strengthen buildings and critical infrastructure against disaster forces.','items':['Seismic retrofitting','Flood-resistant construction','Wind-resistant design','Fireproofing materials']},
        {'icon':'🌿','title':'Ecosystem-Based Solutions','desc':'Use natural systems to reduce disaster risk.','items':['Mangrove restoration','Watershed management','Urban green spaces','Wetland conservation']},
        {'icon':'📡','title':'Early Warning Systems','desc':'Deploy monitoring and alert systems for timely warnings.','items':['Seismic sensor networks','River gauge monitoring','Satellite fire detection','Doppler radar systems']},
        {'icon':'📚','title':'Community Education','desc':'Build community resilience through knowledge campaigns.','items':['School programs','Community drills','Public workshops','Social media campaigns']},
        {'icon':'🗺️','title':'Land Use Planning','desc':'Prevent risk through smart zoning and regulations.','items':['Flood zone restrictions','Wildland-Urban Interface zoning','Coastal setback rules','Slope stability regulations']},
        {'icon':'💰','title':'Financial Risk Transfer','desc':'Distribute risk through insurance and financial mechanisms.','items':['Disaster insurance programs','Catastrophe bonds','Microfinance schemes','Government reserve funds']},
    ]
    return render(request,'disaster_app/mitigation.html',{
        'strategies':strategies,
        'plans': OperationalPlan.objects.filter(phase='mitigation')[:6],
    })

def preparedness(request):
    checklist={
        'Home Emergency Kit':[('Water (1 gallon/person/day for 3 days)',False),('Non-perishable food for 3 days',False),('Battery-powered or hand-crank radio',False),('Flashlight and extra batteries',False),('First aid kit',False),('Whistle to signal for help',False),('Dust masks',False),('Plastic sheeting and duct tape',False),('Moist towelettes and garbage bags',False),('Wrench or pliers to turn off utilities',False),('Manual can opener',False),('Local maps',False),('Cell phone with chargers and backup battery',False)],
        'Family Emergency Plan':[('Identify household meeting place',False),('Choose out-of-area emergency contact',False),('Know how to turn off utilities',False),('Practice evacuation routes',False),('Keep copies of vital documents',False),('Know nearest shelter locations',False)],
        'Special Considerations':[('Plan for pets and service animals',False),('Prepare for infants and children',False),('Account for elderly family members',False),('Plan for medications and medical equipment',False),('Consider people with disabilities',False)],
    }
    return render(request,'disaster_app/preparedness.html',{
        'checklist':checklist,
        'plans': OperationalPlan.objects.filter(phase='preparedness')[:6],
        'shelters': EmergencyShelter.objects.filter(is_active=True)[:6],
    })

def response(request):
    phases=[
        {'phase':'0-24 Hours','title':'Immediate Response','color':'#dc3545','icon':'🚨','actions':['Activate Emergency Operations Center','Deploy search and rescue teams','Establish incident command','Assess life-safety needs','Open emergency shelters','Issue public warnings','Request mutual aid']},
        {'phase':'1-3 Days','title':'Short-term Response','color':'#fd7e14','icon':'🏥','actions':['Conduct rapid damage assessments','Distribute emergency supplies','Establish family reunification centers','Restore critical utilities','Coordinate medical support','Set up public hotlines','Begin debris clearance']},
        {'phase':'3-14 Days','title':'Extended Response','color':'#ffc107','icon':'🤝','actions':['Transition to recovery mode','Open disaster assistance centers','Coordinate volunteer organizations','Provide temporary housing','Begin damage documentation','Apply for disaster declarations','Support mental health services']},
        {'phase':'2+ Weeks','title':'Recovery & Rebuild','color':'#28a745','icon':'🏗️','actions':['Implement long-term recovery plans','Coordinate reconstruction','Support economic recovery','Rebuild infrastructure','Conduct after-action reviews','Revise emergency plans','Invest in hazard mitigation']},
    ]
    emergency_contacts=[{'name':'National Emergency','number':'112','icon':'📞'},{'name':'Police','number':'100','icon':'👮'},{'name':'Fire Brigade','number':'101','icon':'🚒'},{'name':'Ambulance','number':'102','icon':'🚑'},{'name':'Disaster Mgmt','number':'108','icon':'🆘'},{'name':'Coast Guard','number':'1554','icon':'⚓'}]
    return render(request,'disaster_app/response.html',{
        'phases':phases,
        'emergency_contacts':emergency_contacts,
        'plans': OperationalPlan.objects.filter(phase='response')[:6],
        'resource_requests': ResourceRequest.objects.exclude(status='fulfilled')[:6],
        'shelters': EmergencyShelter.objects.filter(is_active=True)[:6],
        'sos_open_count': SosRequest.objects.filter(status='open').count(),
    })

# ── DISASTER MODULE PAGES ─────────────────────────────────────────────────────
def earthquakes(request):
    data,source = fetch_live_earthquakes()
    map_points=[]
    for r in data[:300]:
        try: map_points.append({'lat':float(r['latitude']),'lng':float(r['longitude']),'title':r.get('place','Unknown'),'mag':float(r.get('magnitude',0)),'risk':r.get('risk_level','Low')})
        except: pass
    mags=[float(r.get('magnitude',0)) for r in data if r.get('magnitude')]
    return render(request,'disaster_app/earthquakes.html',{
        'data':data[:250],'total':len(data),
        'high_risk':len([r for r in data if r.get('risk_level')=='High']),
        'med_risk':len([r for r in data if r.get('risk_level')=='Medium']),
        'low_risk':len([r for r in data if r.get('risk_level')=='Low']),
        'map_points_json':json.dumps(map_points),'max_mag':round(max(mags),1) if mags else 0,
        'data_source':source,'api_name':'USGS Earthquake Hazards Program','api_scope':'Global — All Magnitudes, Last 24h',
    })

def floods(request):
    data,source = fetch_live_floods()
    map_points=[]
    for r in data[:300]:
        try: map_points.append({'lat':float(r['latitude']),'lng':float(r['longitude']),'title':r.get('station',r.get('place','Unknown')),'level':float(r.get('water_level',0)),'risk':r.get('risk_level','Low')})
        except: pass
    levels=[float(r.get('water_level',0)) for r in data if r.get('water_level')]
    return render(request,'disaster_app/floods.html',{
        'data':data[:250],'total':len(data),
        'high_risk':len([r for r in data if r.get('risk_level')=='High']),
        'map_points_json':json.dumps(map_points),'max_level':round(max(levels),2) if levels else 0,
        'data_source':source,'api_name':'GDACS Global Flood Monitoring','api_scope':'Global — Active Flood Events Worldwide',
    })

def wildfires(request):
    data,source = fetch_live_wildfires()
    map_points=[]
    for r in data[:400]:
        try: map_points.append({'lat':float(r['latitude']),'lng':float(r['longitude']),'intensity':float(r.get('intensity',r.get('brightness',300))),'risk':r.get('risk_level','Nominal'),'place':r.get('place','')})
        except: pass
    return render(request,'disaster_app/wildfires.html',{
        'data':data[:250],'total':len(data),
        'high_risk':len([r for r in data if r.get('risk_level') not in ('Nominal','',None)]),
        'map_points_json':json.dumps(map_points),
        'data_source':source,'api_name':'NASA FIRMS MODIS NRT','api_scope':'Global — Entire Planet (-180,-90 to 180,90), Last 24h',
        'api_key':NASA_FIRMS_KEY,'api_bbox':'-180,-90,180,90 (Entire Globe)',
    })

def cyclones(request):
    data,source = fetch_live_cyclones()
    map_points=[]
    for r in data:
        try: map_points.append({'lat':float(r['latitude']),'lng':float(r['longitude']),'name':r.get('name','Unknown'),'wind':float(r.get('wind_speed',0)),'risk':r.get('risk_level','Low'),'origin':r.get('origin','')})
        except: pass
    winds=[float(r.get('wind_speed',0)) for r in data if r.get('wind_speed')]
    return render(request,'disaster_app/cyclones.html',{
        'data':data,'total':len(data),
        'high_risk':len([r for r in data if r.get('risk_level')=='High']),
        'map_points_json':json.dumps(map_points),'max_wind':round(max(winds),1) if winds else 0,
        'data_source':source,'api_name':'GDACS Global Cyclone Feed','api_scope':'Global — All Ocean Basins, Active Tropical Storms',
    })

# ── AUTH ──────────────────────────────────────────────────────────────────────
def login_view(request):
    if request.user.is_authenticated: return redirect('dashboard')
    form = LoginForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        user = authenticate(request,username=form.cleaned_data['username'],password=form.cleaned_data['password'])
        if user:
            login(request,user); messages.success(request,f'Welcome back, {user.first_name or user.username}!')
            return redirect(request.GET.get('next','dashboard'))
        else: messages.error(request,'Invalid username or password.')
    return render(request,'disaster_app/login.html',{'form':form})

def register_view(request):
    if request.user.is_authenticated: return redirect('dashboard')
    form = RegisterForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        user=form.save(commit=False); user.set_password(form.cleaned_data['password1']); user.save()
        UserProfile.objects.create(user=user); login(request,user)
        Notification.objects.create(
            user=user,
            title='Welcome to DisasterWatch',
            message='Your account is ready. Set your alert subscriptions to start receiving bell notifications.',
            notif_type='system',
        )
        send_system_test_email(
            user,
            'Welcome to DisasterWatch',
            'Your account has been created successfully. This is a test email from DisasterWatch.',
        )
        messages.success(request,'Account created! Welcome to DisasterWatch.')
        return redirect('dashboard')
    return render(request,'disaster_app/register.html',{'form':form})

def logout_view(request):
    logout(request); messages.info(request,'You have been logged out.'); return redirect('home')

# ── DASHBOARD & USER PAGES ────────────────────────────────────────────────────
@login_required
def dashboard(request):
    eq_data,_ = fetch_live_earthquakes(); fl_data,_ = fetch_live_floods()
    wf_data,_ = fetch_live_wildfires(); cy_data,_ = fetch_live_cyclones()
    return render(request,'disaster_app/dashboard.html',{
        'user_alerts':Alert.objects.filter(created_by=request.user).order_by('-created_at')[:5],
        'user_reports':DisasterReport.objects.filter(reporter=request.user).order_by('-created_at')[:5],
        'subscriptions':SubscriptionAlert.objects.filter(user=request.user),
        'recent_alerts':Alert.objects.filter(status='active').order_by('-created_at')[:8],
        'phase_snapshot': phase_snapshot(),
        'recent_resource_requests': ResourceRequest.objects.exclude(status='fulfilled')[:5],
        'active_shelters_count': EmergencyShelter.objects.filter(is_active=True).count(),
        'open_sos_count': SosRequest.objects.filter(status='open').count(),
        'eq_count':len(eq_data),'fl_count':len(fl_data),'wf_count':len(wf_data),'cy_count':len(cy_data),
        'total_alerts':Alert.objects.count(),'active_alerts':Alert.objects.filter(status='active').count(),
        'my_alerts_count':Alert.objects.filter(created_by=request.user).count(),
        'my_reports_count':DisasterReport.objects.filter(reporter=request.user).count(),
    })

@login_required
def create_alert(request):
    form=AlertForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        alert=form.save(commit=False); alert.created_by=request.user; alert.save()
        # Count how many subscribers will be notified (signal handles creation)
        from .models import Notification
        notif_count = Notification.objects.filter(alert=alert).count()
        if notif_count == 0:
            notif_count = create_new_alert_notifications(alert)
        if notif_count:
            messages.success(request, f'Alert created and {notif_count} subscriber(s) notified!')
        else:
            messages.success(request,'Alert created and published!')
        return redirect('alerts_list')
    return render(request,'disaster_app/create_alert.html',{'form':form})

@login_required
def alerts_list(request):
    alerts=Alert.objects.all().order_by('-created_at')
    risk_filter=request.GET.get('risk',''); type_filter=request.GET.get('type','')
    status_filter=request.GET.get('status',''); q=request.GET.get('q','')
    if risk_filter: alerts=alerts.filter(risk_level=risk_filter)
    if type_filter: alerts=alerts.filter(disaster_type=type_filter)
    if status_filter: alerts=alerts.filter(status=status_filter)
    if q: alerts=alerts.filter(Q(title__icontains=q)|Q(location__icontains=q))
    page_obj=Paginator(alerts,15).get_page(request.GET.get('page'))
    return render(request,'disaster_app/alerts_list.html',{'page_obj':page_obj,'risk_filter':risk_filter,'type_filter':type_filter,'status_filter':status_filter,'q':q})

@login_required
def alert_detail(request,pk):
    alert=get_object_or_404(Alert,pk=pk)
    return render(request,'disaster_app/alert_detail.html',{'alert':alert})

@login_required
def delete_alert(request,pk):
    alert=get_object_or_404(Alert,pk=pk,created_by=request.user)
    if request.method=='POST': alert.delete(); messages.success(request,'Alert deleted.'); return redirect('alerts_list')
    return render(request,'disaster_app/confirm_delete.html',{'obj':alert,'type':'Alert'})

@login_required
def submit_report(request):
    form=ReportForm(request.POST or None,request.FILES or None)
    if request.method=='POST' and form.is_valid():
        report=form.save(commit=False)
        report.reporter=request.user
        report.status = 'escalated' if report.urgent_support_needed else 'submitted'
        report.save()
        messages.success(request,'Report submitted! Thank you.'); return redirect('dashboard')
    return render(request,'disaster_app/submit_report.html',{'form':form})

@login_required
def my_reports_list(request):
    reports = DisasterReport.objects.filter(reporter=request.user).order_by('-created_at')
    return render(request, 'disaster_app/my_reports_list.html', {'reports': reports})

@login_required
def profile(request):
    profile_obj,_=UserProfile.objects.get_or_create(user=request.user)
    form=ProfileForm(request.POST or None,request.FILES or None,instance=profile_obj)
    if request.method=='POST' and form.is_valid():
        request.user.first_name=request.POST.get('first_name','')
        request.user.last_name=request.POST.get('last_name','')
        request.user.email=request.POST.get('email','')
        request.user.save(); form.save(); messages.success(request,'Profile updated!'); return redirect('profile')
    return render(request,'disaster_app/profile.html',{'form':form,'profile_obj':profile_obj})

@login_required
def manage_subscriptions(request):
    if request.method=='POST':
        SubscriptionAlert.objects.filter(user=request.user).delete()
        saved_count = 0
        for dtype in ['earthquake','flood','wildfire','cyclone']:
            if request.POST.get(f'sub_{dtype}'):
                SubscriptionAlert.objects.create(user=request.user,disaster_type=dtype,
                    min_risk_level=request.POST.get(f'risk_{dtype}','High'),
                    location_keyword=request.POST.get(f'location_{dtype}','').strip(),
                    email_notify=bool(request.POST.get(f'email_{dtype}')),
                    notify_on_resolution=bool(request.POST.get(f'resolve_{dtype}')))
                saved_count += 1
        Notification.objects.create(
            user=request.user,
            title='Subscriptions Updated',
            message=f'Your alert preferences were saved successfully for {saved_count} disaster type(s).',
            notif_type='system',
        )
        if saved_count:
            email_ok = send_system_test_email(
                request.user,
                'DisasterWatch subscription test',
                f'Your subscriptions were saved for {saved_count} disaster type(s). If you received this, email delivery is working.',
            )
            if email_ok:
                messages.success(request, 'Test email sent successfully.')
        messages.success(request,'Subscription preferences saved!'); return redirect('manage_subscriptions')
    subscriptions={s.disaster_type:s for s in SubscriptionAlert.objects.filter(user=request.user)}
    return render(request,'disaster_app/subscriptions.html',{'subscriptions':subscriptions})


@login_required
def operations_center(request):
    return render(request, 'disaster_app/operations_center.html', {
        'critical_alerts': Alert.objects.filter(status='active', risk_level__in=['High', 'Critical']).order_by('-created_at')[:8],
        'open_requests': ResourceRequest.objects.exclude(status='fulfilled').order_by('-created_at')[:8],
        'recent_reports': DisasterReport.objects.select_related('reporter').order_by('-created_at')[:8],
        'phase_snapshot': phase_snapshot(),
        'report_stats': {
            'escalated': DisasterReport.objects.filter(status='escalated').count(),
            'verified': DisasterReport.objects.filter(status='verified').count(),
            'urgent': DisasterReport.objects.filter(urgent_support_needed=True).count(),
        },
        'shelters': EmergencyShelter.objects.filter(is_active=True)[:6],
        'open_sos': SosRequest.objects.filter(status='open').order_by('-created_at')[:6],
    })


@login_required
def plan_board(request):
    form = OperationalPlanForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        plan = form.save(commit=False)
        plan.owner = request.user
        plan.save()
        messages.success(request, 'Operational plan saved.')
        return redirect('plan_board')
    grouped_plans = {label: OperationalPlan.objects.filter(phase=phase) for phase, label in OperationalPlan.PHASE_CHOICES}
    return render(request, 'disaster_app/plan_board.html', {'form': form, 'grouped_plans': grouped_plans})


@login_required
def resource_center(request):
    form = ResourceRequestForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        item = form.save(commit=False)
        item.requested_by = request.user
        item.save()
        messages.success(request, 'Resource request logged.')
        return redirect('resource_center')
    return render(request, 'disaster_app/resource_center.html', {
        'form': form,
        'requests': ResourceRequest.objects.select_related('requested_by').order_by('-created_at'),
    })


@login_required
def shelter_center(request):
    form = EmergencyShelterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Shelter saved.')
        return redirect('shelter_center')
    return render(request, 'disaster_app/shelter_center.html', {
        'form': form,
        'shelters': EmergencyShelter.objects.order_by('location', 'name'),
    })


def sos_request(request):
    form = SosRequestForm(request.POST or None)
    form.fields['shelter'].queryset = EmergencyShelter.objects.filter(is_active=True)
    if request.method == 'POST' and form.is_valid():
        sos = form.save(commit=False)
        if request.user.is_authenticated:
            sos.requester = request.user
        sos.save()
        messages.success(request, 'SOS request submitted. Response teams can now view it.')
        return redirect('response')
    return render(request, 'disaster_app/sos_request.html', {'form': form})

# ── API ENDPOINTS ─────────────────────────────────────────────────────────────
def api_alerts(request):
    alerts=Alert.objects.filter(is_public=True,status='active').values('id','disaster_type','title','location','risk_level','latitude','longitude','created_at')
    return JsonResponse({'alerts':list(alerts)},safe=False)

def api_stats(request):
    eq_data,eq_src=fetch_live_earthquakes(); fl_data,fl_src=fetch_live_floods()
    wf_data,wf_src=fetch_live_wildfires(); cy_data,cy_src=fetch_live_cyclones()
    return JsonResponse({
        'earthquakes':  {'count':len(eq_data),'source':eq_src,'api':'USGS Earthquake Hazards Program','scope':'Global — All Magnitudes, Last 24h','url':USGS_EQ_URL},
        'wildfires':    {'count':len(wf_data),'source':wf_src,'api':'NASA FIRMS MODIS NRT','scope':'Global — Entire Planet (-180,-90 to 180,90), Last 24h','key':NASA_FIRMS_KEY,'url':NASA_FIRMS_URL},
        'floods':       {'count':len(fl_data),'source':fl_src,'api':'GDACS Global Flood Feed','scope':'Global — Active Flood Events Worldwide','url':GDACS_FLOOD_URL},
        'cyclones':     {'count':len(cy_data),'source':cy_src,'api':'GDACS Global Cyclone Feed','scope':'Global — All Ocean Basins, Active Tropical Storms','url':GDACS_CYCLONE_URL},
        'active_alerts':Alert.objects.filter(status='active').count(),
        'resource_requests': ResourceRequest.objects.exclude(status='fulfilled').count(),
        'active_shelters': EmergencyShelter.objects.filter(is_active=True).count(),
        'open_sos': SosRequest.objects.filter(status='open').count(),
    })

# ── NOTIFICATION VIEWS ────────────────────────────────────────────────────────

@login_required
def notifications_list(request):
    """Full notification inbox page."""
    notifs = Notification.objects.filter(user=request.user).order_by('-created_at')
    notifs.filter(is_read=False).update(is_read=True)
    page_obj = Paginator(notifs, 20).get_page(request.GET.get('page'))
    return render(request, 'disaster_app/notifications.html', {'page_obj': page_obj})

def api_notifications(request):
    """JSON: unread count + latest 10 notifications for the bell dropdown."""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'unauthenticated'}, status=401)
    notifs = Notification.objects.filter(user=request.user).order_by('-created_at')[:10]
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    data = []
    for n in notifs:
        data.append({
            'id': n.id,
            'title': n.title,
            'message': n.message[:120],
            'notif_type': n.notif_type,
            'disaster_type': n.disaster_type,
            'icon': n.get_icon(),
            'is_read': n.is_read,
            'created_at': n.created_at.strftime('%b %d, %H:%M'),
            'alert_id': n.alert_id,
        })
    return JsonResponse({'unread': unread_count, 'notifications': data})

def api_mark_notifications_read(request):
    """POST: mark all (or specific IDs) as read."""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'unauthenticated'}, status=401)
    if request.method == 'POST':
        ids = request.POST.getlist('ids[]')
        if ids:
            Notification.objects.filter(user=request.user, id__in=ids).update(is_read=True)
        else:
            Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return JsonResponse({'status': 'ok'})


# ── ALL SUBMITTED REPORTS (Staff/Admin view) ──────────────────────────────────

@login_required
def all_reports_list(request):
    """
    Show ALL submitted disaster reports.
    Staff/superusers see every report with verify & delete controls.
    Regular users see only their own reports (same as my_reports_list).
    """
    if request.user.is_staff or request.user.is_superuser:
        reports = DisasterReport.objects.select_related('reporter').order_by('-created_at')
    else:
        reports = DisasterReport.objects.filter(reporter=request.user).order_by('-created_at')

    # Filters
    dtype = request.GET.get('type', '')
    risk  = request.GET.get('risk', '')
    status_filter = request.GET.get('status', '')   # 'verified' | 'pending'
    q     = request.GET.get('q', '').strip()

    if dtype:
        reports = reports.filter(disaster_type=dtype)
    if risk:
        reports = reports.filter(risk_level=risk)
    if status_filter == 'verified':
        reports = reports.filter(verified=True)
    elif status_filter == 'pending':
        reports = reports.filter(verified=False)
    elif status_filter:
        reports = reports.filter(status=status_filter)
    if q:
        reports = reports.filter(
            Q(title__icontains=q) | Q(location__icontains=q) | Q(description__icontains=q)
        )

    page_obj = Paginator(reports, 15).get_page(request.GET.get('page'))

    context = {
        'page_obj':      page_obj,
        'total':         reports.count(),
        'verified_count': reports.filter(verified=True).count(),
        'pending_count':  reports.filter(verified=False).count(),
        'disaster_types': DisasterReport.DISASTER_TYPES,
        'risk_levels':    DisasterReport.RISK_LEVELS,
        'filter_type':    dtype,
        'filter_risk':    risk,
        'filter_status':  status_filter,
        'filter_q':       q,
        'report_statuses': DisasterReport.STATUS_CHOICES,
        'is_staff':       request.user.is_staff or request.user.is_superuser,
    }
    return render(request, 'disaster_app/all_reports_list.html', context)


@login_required
def verify_report(request, pk):
    """Toggle verified status on a report (staff only)."""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, "Permission denied.")
        return redirect('all_reports_list')
    report = get_object_or_404(DisasterReport, pk=pk)
    report.verified = not report.verified
    report.status = 'verified' if report.verified else 'triaged'
    report.save(update_fields=['verified', 'status'])
    action = "verified" if report.verified else "unverified"
    messages.success(request, f'Report "{report.title}" marked as {action}.')
    return redirect(request.META.get('HTTP_REFERER', 'all_reports_list'))


@login_required
def delete_report(request, pk):
    """Delete a report (owner or staff)."""
    report = get_object_or_404(DisasterReport, pk=pk)
    if request.user != report.reporter and not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, "Permission denied.")
        return redirect('all_reports_list')
    if request.method == 'POST':
        report.delete()
        messages.success(request, f'Report "{report.title}" deleted.')
        return redirect('all_reports_list')
    return render(request, 'disaster_app/confirm_delete.html', {'object': report, 'type': 'Report'})
