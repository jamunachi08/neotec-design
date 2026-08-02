app_name = "neotec"
app_title = "Neotec"
app_publisher = "Your Company"
app_description = "B2C e-commerce storefront powered by Frappe Builder and ERPNext"
app_email = "you@neotec.example"
app_license = "mit"

use_json_request_body = True

required_apps = ["frappe", "erpnext", "payments", "builder"]

add_to_apps_screen = [
	{
		"name": "neotec",
		"logo": "/assets/neotec/frontend/neotec-logo.svg",
		"title": "Neotec",
		"route": "/neotec",
		"has_permission": "neotec.api.admin.check_app_permission",
	}
]

website_route_rules = [
	{"from_route": "/neotec/<path:app_path>", "to_route": "neotec"},
]

override_doctype_class = {
	"Payment Request": "neotec.overrides.payment_request.NeotecPaymentRequest",
}

after_install = "neotec.install.after_install"
after_migrate = "neotec.install.after_migrate"

on_session_creation = "neotec.storefront.cart.merge_guest_cart"

# fulfillment + carrier tracking config is unchanged in shape, just renamed
neotec_fulfillment_providers = {
	"manual": "neotec.fulfillment.providers.manual.ManualProvider",
	"amazon_mcf": "neotec.fulfillment.providers.amazon.AmazonProvider",
}

neotec_carrier_tracking_urls = {
	"Delhivery": "https://www.delhivery.com/track/package/{tracking_number}",
	"Bluedart": "https://www.bluedart.com/tracking/{tracking_number}",
	"DTDC": "https://www.dtdc.in/tracking/{tracking_number}",
}

scheduler_events = {
	"daily": [
		"neotec.storefront.cart.cleanup_carts",
	],
	"hourly": [
		"neotec.fulfillment.service.sync_open_shipments",
	],
}

before_tests = "neotec.install.before_tests"

export_python_type_annotations = True
require_type_annotated_api_methods = True

# NOTE: the upstream hook keys are named `shop_fulfillment_providers` /
# `shop_carrier_tracking_urls` and are read by name elsewhere in the app
# (fulfillment/provider.py, fulfillment/service.py). If you rename the hook
# keys as above, grep for "shop_fulfillment_providers" and
# "shop_carrier_tracking_urls" across the codebase and update the readers to
# match, or keep the hook keys as-is and only rename the *values*. Renaming a
# hook *key* is a bigger surface than renaming the app — pick one
# consistently rather than doing it half way.
