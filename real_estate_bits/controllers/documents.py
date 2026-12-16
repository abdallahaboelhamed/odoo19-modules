# -*- coding: utf-8 -*-

import base64
import io
import json
import logging
import zipfile
from contextlib import ExitStack

from markupsafe import Markup
from werkzeug.exceptions import Forbidden

from odoo import Command, http
from odoo.exceptions import AccessError
from odoo.http import request, content_disposition
from odoo.tools.translate import _

logger = logging.getLogger(__name__)


# class ShareRoute(http.Controller):
