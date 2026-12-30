from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import render
from django.utils import timezone

from apps.analyses.models import AnalysisOrder
from apps.caisse.models import Payment
from apps.patients.models import Patient


@login_required
def home(request):
    today = timezone.localdate()
    recettes = Payment.objects.filter(created_at__date=today, cancelled=False).aggregate(t=Sum("amount"))["t"] or 0
    stats = {
        "patients": Patient.objects.count(),
        "nouveaux": Patient.objects.filter(created_at__date=today).count(),
        "analyses_jour": AnalysisOrder.objects.filter(created_at__date=today).count(),
        "en_attente": AnalysisOrder.objects.exclude(status__in=["VALIDE", "ANNULE"]).count(),
        "recettes_jour": recettes,
    }
    return render(request, "dashboard/home.html", {"stats": stats})


# ---- PWA (application installable) ----
import json
from django.http import HttpResponse
from django.templatetags.static import static


def pwa_manifest(request):
    from apps.administration.models import LabSettings
    lab = LabSettings.load()
    nom = lab.nom or "LABCOM"
    data = {
        "name": nom,
        "short_name": nom[:12],
        "description": "Gestion de laboratoire d'analyses médicales",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "orientation": "portrait-primary",
        "lang": "fr",
        "background_color": "#eef3fb",
        "theme_color": "#1e63d6",
        "icons": [
            {"src": static("pwa/icon-192.png"), "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": static("pwa/icon-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": static("pwa/icon-maskable-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    resp = HttpResponse(json.dumps(data, ensure_ascii=False), content_type="application/manifest+json")
    resp["Cache-Control"] = "no-cache"
    return resp


SW_JS = """
const CACHE = "labcom-v1";
const PRECACHE = ["/offline/", "/static/pwa/icon-192.png"];

self.addEventListener("install", function (event) {
  event.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(PRECACHE); }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener("activate", function (event) {
  event.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener("fetch", function (event) {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (req.mode === "navigate") {
    event.respondWith(fetch(req).catch(function () { return caches.match("/offline/"); }));
    return;
  }
  if (url.pathname.indexOf("/static/") === 0) {
    event.respondWith(caches.open(CACHE).then(function (cache) {
      return cache.match(req).then(function (cached) {
        const network = fetch(req).then(function (resp) {
          if (resp && resp.status === 200) cache.put(req, resp.clone());
          return resp;
        }).catch(function () { return cached; });
        return cached || network;
      });
    }));
  }
});
"""


def pwa_service_worker(request):
    resp = HttpResponse(SW_JS, content_type="application/javascript")
    resp["Service-Worker-Allowed"] = "/"
    resp["Cache-Control"] = "no-cache"
    return resp


def pwa_offline(request):
    return render(request, "pwa/offline.html")
