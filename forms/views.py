from django.shortcuts import get_object_or_404,render
from forms.models import Forms,FormFields,FieldTypes,FormResults
from calls.models import CDR
from main.models import Categories
from django.http import HttpResponseNotAllowed, JsonResponse
from django.forms.models import model_to_dict
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST

@login_required
def forms(request,formid=False):
    data = {"title":"Forms"}

    if request.method == 'POST':
        try:
            form = Forms()
            act = 'creat'
            posted_formid = request.POST.get('formid', '')
            if posted_formid:
                form = Forms.objects.get(pk=posted_formid)
                act = 'updat'

            form.form_name = request.POST.get('form_name')
            form.form_layout = request.POST.get('form_layout')
            form.form_description= request.POST.get('form_description')
            form.form_status = request.POST.get('form_status')
            form.form_by = request.user

            form.save()
            data['message'] = "Form %sed successfully" % act
        except Exception as e:
            data['message'] = "Error %sing form: %s " % (act,e.args[0])


    data['forms'] = Forms.objects.all()


    return render(request,'forms/forms.html',data)

@login_required
def form(request,formid,format=False):
    data = {"title":"Forms"}
    code = 200

    form = get_object_or_404(Forms, pk=formid)
    if request.method == 'POST':
        act = 'creat'
        try:
            if request.POST.get('fieldid',False):
                field = get_object_or_404(form.form_fields, pk=request.POST.get('fieldid',False))
                act = 'updat'
            else:
                field = FormFields()
                act = 'creat'

            field_name = request.POST.get('field_name', '').strip()
            if not field_name:
                return JsonResponse({'message': 'Enter a field name.'}, status=400)
            field.field_name = field_name
            field.field_type = get_object_or_404(FieldTypes, pk=request.POST.get('field_type'))

            if request.POST.get('field_options',False):
                field.field_categories = get_object_or_404(Categories, pk=request.POST.get('field_options'))
            else:
                field.field_categories = None

            relevance_id = request.POST.get('field_relevance', '').strip()
            if relevance_id:
                try:
                    field.field_relevance = FormFields.objects.get(pk=int(relevance_id))
                except (ValueError, FormFields.DoesNotExist):
                    return JsonResponse({'message': 'Choose a valid relevance field.'}, status=400)
            else:
                field.field_relevance = None

            field.field_issub = request.POST.get('field_issub', '').lower() in {'on', 'true', '1'}
            if field.field_issub:
                parent_id = request.POST.get('field_parent', '').strip()
                if not parent_id:
                    return JsonResponse({'message': 'Choose a parent field for this subfield.'}, status=400)
                try:
                    field.field_parent = form.form_fields.get(pk=int(parent_id))
                except (ValueError, FormFields.DoesNotExist):
                    return JsonResponse({'message': 'Choose a valid parent field.'}, status=400)
                if field.field_parent.pk == getattr(field, 'pk', None):
                    return JsonResponse({'message': 'A field cannot be its own parent.'}, status=400)
            else:
                field.field_parent = None

            field.field_relevance_value = request.POST.get('field_relevance_value')

            if request.POST.get('field_min',False):
                field.field_min = request.POST.get('field_min')
            else:
                field.field_min = None
            if request.POST.get('field_max',False):
                field.field_max = request.POST.get('field_max')
            else:
                field.field_max = None
            if request.POST.get('field_length',False):
                field.field_length = request.POST.get('field_length')
            else:
                field.field_length = None

            field.field_contains = request.POST.get('field_contains', '')
            
            field.field_regex = request.POST.get('field_regex', '')
            field.field_description = request.POST.get('field_description', '')

            if request.POST.get('field_section',False):
                try:
                    field.field_section = form.form_fields.get(pk=request.POST.get('field_section'))
                except FormFields.DoesNotExist:
                    return JsonResponse({'message': 'Choose a valid section from this form.'}, status=400)
            else:
                field.field_section = None

            field.field_required = True if  request.POST.get('field_required') else False
            # field.field_sub_section = request.POST.get('field_sub_section')
            field.field_by = request.user
            field.save()
            form.form_fields.add(field)
            field.save()
            
            data['message'] = "Field %sed successfully" % act
            code = 201
        except (FieldTypes.DoesNotExist, Categories.DoesNotExist, ValueError, TypeError):
            return JsonResponse({'message': 'Choose valid field options and try again.'}, status=400)
        except Exception as e:
            data['message'] = "Error %sing field: %s " % (act,e.args[0])
            code = 500
            
        return JsonResponse(data,status=code)
    if format:
        data['categories'] = list(Categories.objects.all().values())
        data['types'] = list(FieldTypes.objects.all().values())
        data['fields'] = list(form.form_fields.all().values())
        data['form'] = dict(model_to_dict(form)) #.refresh_from_db
        data['form'].update({"form_fields":[]})

        sections = list(form.form_fields.filter(field_type__type_name__iexact='Section').values())
        
        data['sections'] = []

        for section in sections:
            section['fields'] = list(form.form_fields.filter(field_section=section.get('id'),field_status=True).values())

            data['sections'].append(section)
        if format == 'json':
            return JsonResponse(data,status=code)
        elif format=='html':
            data['sections'] = [
                {
                    'section': section,
                    'fields': form.form_fields.filter(
                        field_section=section,
                        field_status=True,
                    ).select_related('field_type'),
                }
                for section in form.form_fields.filter(field_type__type_name__iexact='Section')
            ]
            return render(request,'forms/qa-form.html',data)

    else:
        data['categories'] = Categories.objects.all()
        data['types'] = FieldTypes.objects.all()
        data['form'] = form #.refresh_from_db
        data['selectfields'] = form.form_fields.filter(field_type=4)
        data['sections'] = form.form_fields.filter(field_type__type_name__iexact='Section')
        data['fields'] = form.form_fields.all()
        data['preview_sections'] = [
            {
                'section': section,
                'fields': form.form_fields.filter(field_section=section, field_status=True).select_related('field_type'),
            }
            for section in data['sections']
        ]
        
    return render(request,'forms/form.html',data)

@login_required
def form_field(request,fieldid,action=False):
    data = {}
    field = get_object_or_404(FormFields, pk=fieldid)

    if action:
        if request.method != 'POST':
            return HttpResponseNotAllowed(['POST'])
        if action in ['activate','deactivate']:
            try:
                field.field_status = True if action == 'activate' else False
                field.save()
                data['message'] = "Field %sd successfully" % action
                code = 200
            except Exception as e:
                data['message'] = "Could not %s field, try again!" % action
                code = 500
        
        else:
            return JsonResponse({'message': 'Choose a valid field action.'}, status=400)
        return JsonResponse(data,status = code)
    
    data['field'] = field
    data['categories'] = Categories.objects.all()
    data['types'] = FieldTypes.objects.all()
    data['form'] = form = Forms.objects.get(form_fields__id=data['field'].id)
    
    data['selectfields'] = form.form_fields.filter(field_type=4)
    data['sections'] = form.form_fields.filter(field_type__type_name__iexact='Section')
    data['fields'] = form.form_fields.all()

    return render(request,'forms/edit-field.html',data)

@login_required
@require_POST
def form_submit(request,formid):
    data = {"title":"Forms"}
    code = 200

    form = Forms.objects.get(pk=formid)
    if request.method == 'POST':
        try:
            formresult = FormResults()
            if request.POST.get('callid',False):
                formresult.result_cdr = CDR.objects.get(pk=request.POST.get('callid'))
                
            formresult.result_by = request.user
            formresult.result_form = form

            results = {'total':0,'max':0}

            for k in request.POST.keys():
                result = {}
                if k.isdigit():
                    val = request.POST.get(k)
                    quiz = FormFields.objects.get(pk=k) # =  k[len(name):]
                    result["field"] = {"field_name":quiz.field_name,"field_max":quiz.field_max,"type":quiz.field_type.type_name,"field_id":k,"field_section":model_to_dict(quiz.field_section)}
                    result['answer'] = val
                
                    sec = f'section_{quiz.field_section.id}'
                    
                    if str(val).isdigit():
                        if results.get(sec,False):
                            results[sec] += int(val)
                        else:
                            results[sec] = int(val)
                        results['total'] += int(val)
                    if str(quiz.field_max).isdigit():
                        results['max'] += int(quiz.field_max)
                results[k] = result
            # print("THE RESULTS: %s" % results)
            formresult.form_results = results
            formresult.save()

            # data['results'] = results
            data['message'] = 'Record posted successfully'
            code = 201
        except Exception as e:
            code = 500
            data['message'] = 'Could not save records: %s' % e.args[0]
        return JsonResponse(data,status=code)
