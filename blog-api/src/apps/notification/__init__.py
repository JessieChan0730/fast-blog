"""Notification app — generic in-app notifications keyed to a recipient.

The first concrete use is the admin notice that fires when a non-super
user requests a password reset (see `apps/user/services`). The model
is intentionally generic so future flows (comment moderation pings,
friend-link review notices, etc.) can reuse it without a new table.
"""
