from django.shortcuts import render, redirect
from .models import Note

def note_list(request):
    notes = Note.objects.all().order_by('-created')
    return render(request, 'notesapp/note_list.html', {'notes': notes})

def note_create(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        body = request.POST.get('body')
        if title:
            Note.objects.create(title=title, body=body)
            return redirect('note_list')
    return render(request, 'notesapp/note_create.html')
