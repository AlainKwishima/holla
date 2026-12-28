from rest_framework import serializers
from main.models import Cases,Persons,Categories,Sources,Locations
from api.serializers import UserSerializer

class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Locations
        fields =   '__all__'

class PersonsSerializer(serializers.ModelSerializer):
    location = LocationSerializer(many=False, read_only=True)
    class Meta:
        model = Persons
        fields = '__all__'

class CategoriesSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categories
        fields =   '__all__'

class SourcesSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sources
        fields = '__all__'
        
class CasesSerializer(serializers.ModelSerializer):
    case_reporter = PersonsSerializer(many=False, read_only=True)
    case_createdby = UserSerializer(many=False, read_only=True)
    case_category = CategoriesSerializer(many=False, read_only=True)
    customer_type = CategoriesSerializer(many=False, read_only=True)
    product_type = CategoriesSerializer(many=False, read_only=True)
    case_service = CategoriesSerializer(many=False, read_only=True)
    case_subcategory = CategoriesSerializer(many=False, read_only=True)
    case_priority = CategoriesSerializer(many=False, read_only=True)
    case_status = CategoriesSerializer(many=False, read_only=True)
    case_escalated_to = UserSerializer(many=False, read_only=True)
    #action_taken = CategoriesSerializer(many=False, read_only=True)
    # case_category = CategoryField(read_only=True)
    case_source = SourcesSerializer(many=False, read_only=True)
    class Meta:
        model = Cases
        fields = '__all__'
