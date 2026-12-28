from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from users.models import Roles
from calls.models import Aors, Auths, Endpoints

from calls.views import copy_recording


class RecordingCopyTests(SimpleTestCase):
    def test_copy_recording_copies_from_expected_subdirectory(self):
        with TemporaryDirectory() as directory:
            root = Path(directory) / "recordings"
            source = root / "voicemail" / "100-7.wav"
            source.parent.mkdir(parents=True)
            source.write_bytes(b"audio")
            destination = Path(directory) / "media" / "recordings" / "7.wav"

            copied = copy_recording(root, [Path("voicemail/100-7.wav")], destination)

            self.assertTrue(copied)
            self.assertEqual(destination.read_bytes(), b"audio")

    def test_copy_recording_rejects_paths_outside_recording_root(self):
        with TemporaryDirectory() as directory:
            root = Path(directory) / "recordings"
            root.mkdir()
            (Path(directory) / "secret.wav").write_bytes(b"secret")
            destination = Path(directory) / "media" / "secret.wav"

            copied = copy_recording(root, [Path("../secret.wav")], destination)

            self.assertFalse(copied)
            self.assertFalse(destination.exists())


class CallEdgeResponseTests(TestCase):
    def setUp(self):
        role, _ = Roles.objects.get_or_create(pk=2, defaults={'role_name': 'Agent'})
        self.user = get_user_model().objects.create_user(
            email='call-edge@example.invalid', username='call-edge', password='test-only-password',
            firstname='Call', lastname='Tester', province='Kigali', role=role,
        )
        self.client.force_login(self.user)

    def test_missing_audio_cdr_is_not_found(self):
        self.assertEqual(self.client.get(reverse('play_audio', args=['999999'])).status_code, 404)
        self.assertEqual(self.client.get(reverse('qa_file', args=['999999'])).status_code, 404)

    def test_queue_status_without_endpoint_returns_setup_conflict(self):
        response = self.client.post(reverse('queue', args=['1']))
        self.assertEqual(response.status_code, 409)
        self.assertFalse(response.json()['status'])

    def test_unknown_queue_status_returns_bad_request(self):
        response = self.client.post(reverse('queue', args=['unknown']))
        self.assertEqual(response.status_code, 400)

    def test_queue_status_changes_reject_get(self):
        self.assertEqual(self.client.get(reverse('queue', args=['1'])).status_code, 405)

    def test_ami_actions_without_endpoint_return_setup_conflict(self):
        transfer = self.client.post(reverse('call_transfer', args=['3001']), {'caller': 'channel-1', 'agent': 'agent-1'})
        conference = self.client.post(reverse('call_confer'), {'channel': 'channel-1', 'selected': '3001'})
        self.assertEqual(transfer.status_code, 409)
        self.assertEqual(conference.status_code, 409)

    def test_call_poll_handles_stale_active_call_id(self):
        aor = Aors.objects.create(id='edge-aor', aornum=3001, max_contacts=1)
        auth = Auths.objects.create(id='edge-auth', auth_number=3001, username='edge', password='test-only-password')
        endpoint = Endpoints.objects.create(id='3001', aors=aor.id, auth=auth.id, ep_status='ONCALL', cdr='999999')
        self.user.endpoint = endpoint
        self.user.save(update_fields=['endpoint'])

        response = self.client.get(reverse('poll'))

        self.assertEqual(response.status_code, 409)

    def test_qa_pages_show_setup_state_when_required_forms_are_missing(self):
        for path in ('/calls/qa/analyze/', '/calls/qa/results/'):
            with self.subTest(path=path):
                response = self.client.get(path)

                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, 'calls/qa-not-configured.html')

# Create your tests here.
