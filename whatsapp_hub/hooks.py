app_name = "whatsapp_hub"
app_title = "WhatsApp Hub"
app_publisher = "mohammadbharmal9-a11y"
app_description = "WhatsApp-like chat for ERPNext 16: customer WhatsApp via frappe_whatsapp plus internal team chat, full-page UI and Desk bubble"
app_email = "mohammadbharmal9-a11y@users.noreply.github.com"
app_license = "mit"

# Apps
# ------------------

required_apps = ["frappe_whatsapp"]

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "whatsapp_hub",
# 		"logo": "/assets/whatsapp_hub/logo.png",
# 		"title": "WhatsApp Hub",
# 		"route": "/whatsapp_hub",
# 		"has_permission": "whatsapp_hub.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `whatsapp_hub/dock/whatsapp_hub/whatsapp_hub.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
app_include_css = "whatsapp_hub.bundle.css"
app_include_js = "whatsapp_hub.bundle.js"

# include js, css files in header of web template
# web_include_css = "/assets/whatsapp_hub/css/whatsapp_hub.css"
# web_include_js = "/assets/whatsapp_hub/js/whatsapp_hub.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "whatsapp_hub/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "whatsapp_hub/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "whatsapp_hub.utils.jinja_methods",
# 	"filters": "whatsapp_hub.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "whatsapp_hub.install.before_install"
after_install = "whatsapp_hub.install.after_install"

# Uninstallation
# ------------

before_uninstall = "whatsapp_hub.uninstall.before_uninstall"
# after_uninstall = "whatsapp_hub.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "whatsapp_hub.utils.before_app_install"
# after_app_install = "whatsapp_hub.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "whatsapp_hub.utils.before_app_uninstall"
# after_app_uninstall = "whatsapp_hub.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "whatsapp_hub.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "whatsapp_hub.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "whatsapp_hub.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["whatsapp_hub.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	"WhatsApp Message": {
		"after_insert": "whatsapp_hub.api.chat.on_whatsapp_message_insert",
		"on_update": "whatsapp_hub.api.chat.on_whatsapp_message_update",
	}
}

# DocType Class
# ---------------
# Fix frappe_whatsapp notification template sends with document/image headers
# so the sent PDF/template is recorded as a WhatsApp Message and shown in Hub.
override_doctype_class = {
	"WhatsApp Notification": "whatsapp_hub.overrides.WhatsAppNotification",
}

# Team rooms/messages are participant-only at the DocType layer too (not just
# in our APIs), and chat states are visible only to their owner. System
# Managers are unrestricted. See whatsapp_hub.api.chat permission helpers.
permission_query_conditions = {
	"WA Hub Chat Room": "whatsapp_hub.api.chat.room_permission_query",
	"WA Hub Chat Message": "whatsapp_hub.api.chat.message_permission_query",
	"WA Hub Chat State": "whatsapp_hub.api.chat.state_permission_query",
	"WA Hub Message Reaction": "whatsapp_hub.api.chat.reaction_permission_query",
}

has_permission = {
	"WA Hub Chat Room": "whatsapp_hub.api.chat.room_has_permission",
	"WA Hub Chat Message": "whatsapp_hub.api.chat.message_has_permission",
	"WA Hub Chat State": "whatsapp_hub.api.chat.state_has_permission",
	"WA Hub Message Reaction": "whatsapp_hub.api.chat.reaction_has_permission",
}

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"whatsapp_hub.tasks.all"
# 	],
# 	"daily": [
# 		"whatsapp_hub.tasks.daily"
# 	],
# 	"hourly": [
# 		"whatsapp_hub.tasks.hourly"
# 	],
# 	"weekly": [
# 		"whatsapp_hub.tasks.weekly"
# 	],
# 	"monthly": [
# 		"whatsapp_hub.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "whatsapp_hub.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "whatsapp_hub.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "whatsapp_hub.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "whatsapp_hub.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["whatsapp_hub.utils.before_request"]
# after_request = ["whatsapp_hub.utils.after_request"]

# Job Events
# ----------
# before_job = ["whatsapp_hub.utils.before_job"]
# after_job = ["whatsapp_hub.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"whatsapp_hub.auth.validate"
# ]

# on_social_login = "whatsapp_hub.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

