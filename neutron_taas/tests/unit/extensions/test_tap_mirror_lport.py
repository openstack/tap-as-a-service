# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.

from unittest import mock

from neutron.tests import base
from neutron_lib.api.definitions import tap_mirror as tap_mirror_api
from neutron_lib.api import validators

from neutron_taas.extensions import tap_mirror_lport as lport_ext


class TapMirrorLportExtensionTestCase(base.BaseTestCase):

    def test_extends_tap_mirrors(self):
        attrs = lport_ext.Tap_mirror_lport().get_extended_resources('2.0')[
            tap_mirror_api.COLLECTION_NAME]
        self.assertIn(lport_ext.REMOTE_PORT_ID, attrs)
        self.assertIn(lport_ext.MIRROR_TYPE_LPORT,
                      attrs['mirror_type']['validate']['type:values'])
        self.assertIsNone(attrs['remote_ip']['default'])

    def test_no_own_resources(self):
        self.assertEqual([], lport_ext.Tap_mirror_lport().get_resources())

    def test_directions_values_accept_none_or_integer(self):
        # Integer validation as in ``tap-mirror-both-direction``, plus
        # ``null``; no range is checked here.
        spec = lport_ext.DIRECTION_SPEC['type:dict']
        self.assertEqual({'IN', 'OUT', 'BOTH'}, set(spec))
        for key_spec in spec.values():
            self.assertIn('type:integer_or_none', key_spec)
        for direction in spec:
            self.assertIsNone(validators.validate_dict({direction: None},
                                                       spec))
            for value in (-1, 0, 2 ** 32, '123', 1.0):
                self.assertIsNone(
                    validators.validate_dict({direction: value}, spec), value)
            for value in (True, False, 1.5, '1.5', 'x'):
                self.assertIsNotNone(
                    validators.validate_dict({direction: value}, spec), value)

    def test_integer_or_none_fallback_matches_integer(self):
        # The local validator (used with a neutron-lib that lacks
        # ``integer_or_none``) must behave as ``integer`` plus ``None``.
        self.assertIsNone(lport_ext._validate_integer_or_none(None))
        for value in (-1, 0, 2 ** 32, True, 1.5, 1.0, '123', '1.5', 'x'):
            self.assertEqual(validators.validate_integer(value),
                             lport_ext._validate_integer_or_none(value))
        self.assertEqual(validators.validate_integer(1, [2, 3]),
                         lport_ext._validate_integer_or_none(1, [2, 3]))

    def test_integer_or_none_fallback_registered_when_missing(self):
        # With a neutron-lib that has no ``integer_or_none`` the module
        # registers its own validator on import.
        with mock.patch.dict(validators.validators):
            validators.validators.pop('type:integer_or_none', None)
            lport_ext._register_integer_or_none_validator()
            self.assertIs(lport_ext._validate_integer_or_none,
                          validators.get_validator('integer_or_none'))
            self.assertIsNone(validators.validate_dict(
                {'BOTH': None}, lport_ext.DIRECTION_SPEC['type:dict']))

    def test_integer_or_none_fallback_keeps_existing_validator(self):
        # With a neutron-lib that already has ``integer_or_none`` the
        # existing validator is kept and nothing is registered.
        def existing(data, valid_values=None):
            return None

        with mock.patch.dict(validators.validators,
                             {'type:integer_or_none': existing}):
            lport_ext._register_integer_or_none_validator()
            self.assertIs(existing,
                          validators.get_validator('integer_or_none'))
