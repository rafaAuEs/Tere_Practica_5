# -*- coding: utf-8 -*-
import io
import random

from PIL import Image
from odoo import http
from odoo.http import request


class RandomImageController(http.Controller):
    @http.route('/random/image', type='http', auth='public', csrf=False, methods=['GET'])
    def random_image(self, ancho=300, alto=300, **kwargs):
        try:
            width = max(1, int(ancho))
            height = max(1, int(alto))
        except (TypeError, ValueError):
            width, height = 300, 300

        img = Image.new('RGB', (width, height))
        pixels = img.load()

        for y in range(height):
            for x in range(width):
                pixels[x, y] = (
                    random.randint(0, 255),
                    random.randint(0, 255),
                    random.randint(0, 255),
                )

        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)

        return request.make_response(
            buffer.getvalue(),
            headers=[('Content-Type', 'image/png')],
        )
