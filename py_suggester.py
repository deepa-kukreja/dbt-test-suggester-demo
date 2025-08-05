# py_test_suggester.py
import ast
import sys

def extract_field_names(class_node):
    """Extract just the field names from AnnAssign statements"""
    print(f"🔍 Extracting field names...")

    field_names = []

    for stmt in class_node.body:
        if isinstance(stmt, ast.AnnAssign) and stmt.value:
            # Get the field name from the target
            if isinstance(stmt.target, ast.Name):
                field_name = stmt.target.id
                field_names.append(field_name)
                print(f"  📋 Found field: {field_name}")
            else:
                print(f"  ❓ Weird target type: {type(stmt.target)}")

    return field_names


def get_type_annotation(annotation_node):
    """Convert AST annotation node to readable string"""
    if isinstance(annotation_node, ast.Name):
        # Simple types: str, int, bool
        return annotation_node.id
    elif isinstance(annotation_node, ast.Subscript):
        # Generic types: Optional[str], list[int]
        if isinstance(annotation_node.value, ast.Name):
            base_type = annotation_node.value.id
            if isinstance(annotation_node.slice, ast.Name):
                inner_type = annotation_node.slice.id
                return f"{base_type}[{inner_type}]"
            else:
                return f"{base_type}[...]"
    elif isinstance(annotation_node, ast.Attribute):
        # Module types: datetime.datetime
        if isinstance(annotation_node.value, ast.Name):
            return f"{annotation_node.value.id}.{annotation_node.attr}"

    return "unknown"

def extract_fields_with_types(class_node):
    """Extract field names and their type annotations"""
    print(f"🔍 Extracting fields with types...")

    fields = []

    for stmt in class_node.body:
        if isinstance(stmt, ast.AnnAssign) and stmt.value:
            if isinstance(stmt.target, ast.Name):
                field_name = stmt.target.id
                field_type = get_type_annotation(stmt.annotation)

                fields.append({
                    'name': field_name,
                    'type': field_type
                })

                print(f"  📋 {field_name}: {field_type}")

    return fields

def get_field_definition(value_node):
    """Extract the field type (StringField, BoolField, etc.)"""
    if isinstance(value_node, ast.Call):
        # This is a function call like StringField(...)
        if isinstance(value_node.func, ast.Name):
            return value_node.func.id
        elif isinstance(value_node.func, ast.Attribute):
            # Handle something like module.StringField
            return f"{value_node.func.value.id}.{value_node.func.attr}"

    return "unknown"

def extract_fields_with_definitions(class_node):
    """Extract field names, types, and field definitions"""
    print(f"🔍 Extracting fields with definitions...")

    fields = []

    for stmt in class_node.body:
        if isinstance(stmt, ast.AnnAssign) and stmt.value:
            if isinstance(stmt.target, ast.Name):
                field_name = stmt.target.id
                field_type = get_type_annotation(stmt.annotation)
                field_def = get_field_definition(stmt.value)

                fields.append({
                    'name': field_name,
                    'type': field_type,
                    'definition': field_def
                })

                print(f"  📋 {field_name}: {field_type} = {field_def}")

    return fields


def extract_tests_from_field(value_node):
    """Extract tests=[] parameter from field definition"""
    tests = []

    if isinstance(value_node, ast.Call):
        # Look through all keyword arguments
        for keyword in value_node.keywords:
            if keyword.arg == 'tests':
                print(f"    🧪 Found tests parameter!")

                if isinstance(keyword.value, ast.List):
                    print(f"       Tests list has {len(keyword.value.elts)} items")

                    for test_item in keyword.value.elts:
                        if isinstance(test_item, ast.Call):
                            # Test is a function call like NotNull()
                            if isinstance(test_item.func, ast.Name):
                                test_name = test_item.func.id
                                tests.append(test_name)
                                print(f"       - {test_name}")
                        elif isinstance(test_item, ast.Name):
                            # Test is just a name
                            test_name = test_item.id
                            tests.append(test_name)
                            print(f"       - {test_name}")
                else:
                    print(f"       Tests parameter is not a list: {type(keyword.value)}")

    return tests

def extract_complete_fields(class_node):
    """Extract field names, types, definitions, and tests"""
    print(f"🔍 Extracting complete field information...")

    fields = []

    for stmt in class_node.body:
        if isinstance(stmt, ast.AnnAssign) and stmt.value:
            if isinstance(stmt.target, ast.Name):
                field_name = stmt.target.id
                field_type = get_type_annotation(stmt.annotation)
                field_def = get_field_definition(stmt.value)

                print(f"  📋 Analyzing field: {field_name}")
                existing_tests = extract_tests_from_field(stmt.value)

                fields.append({
                    'name': field_name,
                    'type': field_type,
                    'definition': field_def,
                    'tests': existing_tests,
                    'optional': 'Optional' in field_type
                })

                print(f"     Type: {field_type}, Definition: {field_def}")
                if existing_tests:
                    print(f"     Tests: {existing_tests}")
                else:
                    print(f"     Tests: None")
                print()

    return fields

def find_schema_classes(tree):
    """Find schema classes and extract field names"""
    schema_classes = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            class_name = node.name

            if 'Schema' in class_name:
                print(f"🎯 Analyzing class: {class_name}")

                field_names = extract_field_names(node)

                print(f"\n📊 Summary:")
                print(f"   Total fields found: {len(field_names)}")
                print(f"   Field names: {field_names}")

                fields = extract_complete_fields(node)

                print(f"\n📊 Summary:")
                print(f"   Total fields: {len(fields)}")
                for field in fields:
                    print(f"   • {field['name']}: {field['type']}={field['definition']}")


                schema_classes.append(node)
    return schema_classes


def suggest_missing_tests(field):
    """Suggest tests based on field information"""
    suggestions = []
    field_name = field['name']
    field_type = field['type']
    field_def = field['definition']
    existing_tests = field['tests']
    is_optional = field['optional']

    existing_test_names = [test.lower() for test in existing_tests]

    # ID field patterns
    is_id_field = (
            field_name.lower() == 'id' or
            field_name.lower().endswith('_id') or
            field_name.lower().startswith('id_')
    )

    exclude_from_unique = ['parent_id', 'org_id', 'user_id', 'created_by_id', 'updated_by_id']
    is_excluded_id = any(exclude in field_name.lower() for exclude in exclude_from_unique)

    if is_id_field and not is_excluded_id:
        if not is_optional and 'notnull' not in existing_test_names:
            suggestions.append('NotNull()')
        if 'unique' not in existing_test_names:
            suggestions.append('Unique()')

    # Email patterns
    elif 'email' in field_name.lower():
        if not is_optional and 'notnull' not in existing_test_names:
            suggestions.append('NotNull()')

        # Check if there's already a regex or format test
        has_format_test = any(
            'regex' in test.lower() or
            'format' in test.lower() or
            'pattern' in test.lower() or
            'email' in test.lower()
            for test in existing_tests
        )

        if not has_format_test:
            suggestions.append("dbt_utils.regex_match(regex='^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$')")


    # Timestamp patterns
    elif any(word in field_name.lower() for word in ['created_at', 'updated_at', 'timestamp']):
        if not is_optional and 'notnull' not in existing_test_names:
            suggestions.append('NotNull()')

    # Boolean patterns based on field definition
    elif field_def == 'BoolField':
        if not is_optional and 'notnull' not in existing_test_names:
            suggestions.append('NotNull()')

    # String fields that should not be null
    elif field_def == 'StringField' and not is_optional:
        if 'notnull' not in existing_test_names:
            suggestions.append('NotNull()')

    return suggestions


def generate_columns_yaml(fields, fields_with_suggestions):
    """Generate just the columns section of YAML"""
    yaml_lines = []

    yaml_lines.append("columns:")

    # Generate all columns
    for field in fields:
        field_name = field['name']
        existing_tests = field['tests']

        yaml_lines.append(f"  - name: {field_name}")
        yaml_lines.append(f"    description: # TODO: Add description")
        yaml_lines.append(f"    meta:")
        yaml_lines.append(f"      column_type: {get_sql_type(field)}")

        # Determine all tests (existing + suggested)
        all_tests = existing_tests.copy()
        if field_name in fields_with_suggestions:
            suggested_tests = fields_with_suggestions[field_name]['suggestions']
            # Clean up suggested tests for YAML
            for test in suggested_tests:
                if test.startswith('dbt_utils.regex_match'):
                    all_tests.append(test)  # Keep as-is for special handling
                else:
                    # Clean up test names
                    clean_test = test.replace('()', '').replace('NotNull', 'not_null').replace('Unique', 'unique')
                    if '# Note:' in clean_test:
                        clean_test = clean_test.split(' #')[0].strip()
                    all_tests.append(clean_test)

        if all_tests:
            yaml_lines.append(f"    data_tests:")

            for test in all_tests:
                if test.startswith('dbt_utils.regex_match'):
                    # Handle regex tests
                    yaml_lines.append(f"      - dbt_utils.regex_match:")
                    regex_start = test.find("regex='") + 7
                    regex_end = test.find("')", regex_start)
                    regex_pattern = test[regex_start:regex_end]
                    yaml_lines.append(f"          regex: '{regex_pattern}'")
                else:
                    yaml_lines.append(f"      - {test}")

        yaml_lines.append("")  # Empty line between columns

    return "\n".join(yaml_lines)


def get_sql_type(field):
    """Convert Python field type to SQL type"""
    field_def = field['definition']

    type_mapping = {
        'StringField': 'string',
        'IntField': 'long',
        'BoolField': 'boolean',
        'DateTimeField': 'timestamp',
        'DateField': 'date',
        'FloatField': 'double',
        'ArrayOfStringField': 'array',
    }

    return type_mapping.get(field_def, 'string')

def analyze_python_model(py_file):
    """Main analysis function - columns section only"""
    print(f"📂 Analyzing: {py_file}")

    try:
        with open(py_file, 'r') as f:
            content = f.read()

        tree = ast.parse(content)

        # Find schema class
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and 'Schema' in node.name:
                schema_class_name = node.name
                print(f"🎯 Found schema class: {schema_class_name}")

                fields = extract_complete_fields(node)

                print(f"\n🤖 Test Suggestions:")
                print("=" * 60)

                fields_with_suggestions = {}

                for field in fields:
                    suggestions = suggest_missing_tests(field)

                    if suggestions:
                        fields_with_suggestions[field['name']] = {
                            'suggestions': suggestions,
                            'existing_tests': field['tests']
                        }

                        print(f"❌ {field['name']}: {suggestions}")
                    else:
                        print(f"✅ {field['name']}: looks good")

                # Generate columns YAML
                print("\n" + "=" * 60)
                print("📋 COLUMNS YAML SECTION:")
                print("=" * 60)
                columns_yaml = generate_columns_yaml(fields, fields_with_suggestions)
                print(columns_yaml)
                print("=" * 60)
                print("💡 Copy this columns section into your existing .yml file!")

                break

    except Exception as e:
        print(f"❌ Error: {e}")




def analyze_yaml_tests(yaml_file):
    """Read YAML and suggest missing tests"""
    print(f"📂 Reading: {yaml_file}")

    try:
        with open(yaml_file, 'r') as f:
            data = yaml.safe_load(f)

        model = data['models'][0]
        columns = model.get('columns', [])

        print(f"📊 Found {len(columns)} columns\n")

        # Collect suggestions
        columns_with_suggestions = {}
        suggestions_found = False

        for col in columns:
            col_name = col['name']
            existing_tests = col.get('data_tests', [])
            suggestions = suggest_missing_tests(col_name, existing_tests)

            if suggestions:
                suggestions_found = True
                columns_with_suggestions[col_name] = suggestions

        # Display results
        print("🤖🤖 Test Suggestions:")
        print("=" * 50)

        if suggestions_found:
            for col_name, suggestions in columns_with_suggestions.items():
                # Show existing tests too
                existing_tests = []
                for col in columns:
                    if col['name'] == col_name:
                        existing_tests = col.get('data_tests', [])
                        break

                print(f"❌ {col_name}:")
                if existing_tests:
                    print(f"   Existing: {existing_tests}")
                for suggestion in suggestions:
                    print(f"   + Add: {suggestion}")

            # Generate copy-paste YAML with existing tests preserved
            print("\n" + "=" * 50)
            print("📋 COPY-PASTE YAML (includes existing + new tests):")
            print("=" * 50)
            yaml_output = generate_yaml_output(columns_with_suggestions, columns)
            print(yaml_output)

            print("=" * 50)
            print("💡 This preserves your existing tests and adds the new ones!")

        else:
            print("🎉 All columns look good! No missing tests found.")

    except FileNotFoundError:
        print(f"❌ Error: File '{yaml_file}' not found")
    except Exception as e:
        print(f"❌ Error reading file: {e}")

# Test it
def main():
    """Command line interface"""
    if len(sys.argv) != 2:
        print("Usage: python test_suggester.py <model.py>")
        print("\nExample:")
        print("  python py_suggester.py ../hs-de-workflows/hs_de_workflows/models/bronze/coaching_providers/coaching_providers.py")
        sys.exit(1)

    py_file = sys.argv[1]
    tree = analyze_python_model(py_file)

if __name__ == "__main__":
    main()