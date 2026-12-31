"""Compatibility exports for application.bootstrap."""

from .application import bootstrap as _impl
from .application.bootstrap import _FreshCutoverT as _FreshCutoverT
from .application.bootstrap import _FreshLayoutCo as _FreshLayoutCo
from .application.bootstrap import _FreshLayoutT as _FreshLayoutT
from .application.bootstrap import _ReceiptT as _ReceiptT

FreshProductBootstrap = _impl.FreshProductBootstrap
ReviewedPluginChoices = _impl.ReviewedPluginChoices
_AcceptedBootstrapReview = _impl._AcceptedBootstrapReview
_CutoverReview = _impl._CutoverReview
_FreshCutover = _impl._FreshCutover
_FreshWorkspaceLayout = _impl._FreshWorkspaceLayout
_FreshWorkspaceLayoutResolver = _impl._FreshWorkspaceLayoutResolver
_OpenWorkspaceSettings = _impl._OpenWorkspaceSettings
_PluginBootstrapPolicy = _impl._PluginBootstrapPolicy
_ProductOwner = _impl._ProductOwner
_initial_install_was_enabled = _impl._initial_install_was_enabled
_require_reviewed_bootstrap_history = _impl._require_reviewed_bootstrap_history
_session_bootstrap_completed = _impl._session_bootstrap_completed
bootstrap_product_plugin = _impl.bootstrap_product_plugin
bootstrap_product_plugins = _impl.bootstrap_product_plugins
preserve_removed_product_plugin = _impl.preserve_removed_product_plugin
product_bootstrap_completed = _impl.product_bootstrap_completed
replay_reviewed_product_plugins = _impl.replay_reviewed_product_plugins
route_project_package = _impl.route_project_package
