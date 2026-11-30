from django.test import TestCase, Client
from django.urls import reverse
from .models import Note

class NoteModelTests(TestCase):
    def test_note_creation(self):
        note = Note.objects.create(title="Test Title", body="Test Body")
        self.assertEqual(note.title, "Test Title")
        self.assertEqual(note.body, "Test Body")
        self.assertEqual(str(note), "Test Title")

class NoteViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.list_url = reverse('note_list')
        self.create_url = reverse('note_create')

    def test_note_list_view(self):
        Note.objects.create(title="Note 1", body="Body 1")
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Note 1")

    def test_note_create_view_get(self):
        response = self.client.get(self.create_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "New Note")

    def test_note_create_view_post(self):
        response = self.client.post(self.create_url, {
            'title': 'Posted Title',
            'body': 'Posted Body'
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Note.objects.count(), 1)
        note = Note.objects.first()
        self.assertEqual(note.title, 'Posted Title')
