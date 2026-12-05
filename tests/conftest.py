# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Fixtures partagées pour les tests hors ligne et d'intégration du registre des procédures.
"""

import os
import sys

import pytest
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import get_grist_credentials


@pytest.fixture(autouse=True)
def _bloquer_reseau_hors_integration(request, monkeypatch):
    """Garantit qu'aucun appel HTTP réel n'est émis dans la suite hors ligne."""
    if request.node.get_closest_marker("integration") is not None:
        return

    def _interdit(*args, **kwargs):
        raise AssertionError(
            "Appel réseau réel interdit dans les tests hors ligne (utilisez monkeypatch)."
        )

    monkeypatch.setattr(requests.Session, "request", _interdit)


@pytest.fixture(scope="session")
def grist_client():
    """Fournit l'URL de base de l'API Grist et les en-têtes d'authentification."""
    api_url, api_key = get_grist_credentials()
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    return api_url, headers
