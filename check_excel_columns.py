#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
import re

def check_excel_columns():
    """التحقق من عمودي id و specification في ملف Excel"""
    try:
        # قراءة ملف Excel
        df = pd.read_excel('ndmo_interactive_enhanced.xlsx')
        
        print(f"إجمالي الصفوف في الملف: {len(df)}")
        print(f"الأعمدة المتاحة: {df.columns.tolist()}")
        
        # التحقق من عمود id
        print(f"\n=== تحليل عمود 'id' ===")
        id_column = df['id']
        
        # حساب القيم الفارغة
        empty_ids = id_column.isna().sum()
        print(f"القيم الفارغة في عمود id: {empty_ids}")
        
        # حساب القيم غير الفارغة
        valid_ids = id_column.notna().sum()
        print(f"القيم الصحيحة في عمود id: {valid_ids}")
        
        # عرض بعض الأمثلة
        print(f"\nأمثلة على القيم في عمود id:")
        for i, value in enumerate(id_column.dropna().head(10)):
            print(f"  {i+1}. {value}")
        
        # التحقق من عمود specification
        print(f"\n=== تحليل عمود 'specification' ===")
        spec_column = df['specification']
        
        # حساب القيم الفارغة
        empty_specs = spec_column.isna().sum()
        print(f"القيم الفارغة في عمود specification: {empty_specs}")
        
        # حساب القيم غير الفارغة
        valid_specs = spec_column.notna().sum()
        print(f"القيم الصحيحة في عمود specification: {valid_specs}")
        
        # عرض بعض الأمثلة
        print(f"\nأمثلة على القيم في عمود specification:")
        for i, value in enumerate(spec_column.dropna().head(5)):
            print(f"  {i+1}. {str(value)[:100]}...")
        
        # التحقق من الصفوف التي تحتوي على id صحيح
        print(f"\n=== تحليل الصفوف مع id صحيح ===")
        valid_rows = df[df['id'].notna()]
        print(f"عدد الصفوف مع id صحيح: {len(valid_rows)}")
        
        # التحقق من الصفوف التي تحتوي على specification صحيح
        valid_spec_rows = df[df['specification'].notna()]
        print(f"عدد الصفوف مع specification صحيح: {len(valid_spec_rows)}")
        
        # التحقق من الصفوف التي تحتوي على كليهما
        both_valid = df[df['id'].notna() & df['specification'].notna()]
        print(f"عدد الصفوف مع id و specification صحيحين: {len(both_valid)}")
        
        # تحليل المعايير حسب النمط
        print(f"\n=== تحليل المعايير حسب النمط ===")
        pattern = r'([A-Z]{2,3})\.([0-9]+)\.([0-9]+)'
        
        valid_criteria = []
        for _, row in valid_rows.iterrows():
            criterion_id = row['id']
            if isinstance(criterion_id, str):
                matches = re.findall(pattern, criterion_id)
                if matches:
                    valid_criteria.append(criterion_id)
        
        print(f"عدد المعايير بصيغة صحيحة (مثل BIA.1.1): {len(valid_criteria)}")
        
        # عرض بعض المعايير الصحيحة
        print(f"\nأمثلة على المعايير الصحيحة:")
        for i, criterion in enumerate(valid_criteria[:10]):
            print(f"  {i+1}. {criterion}")
        
        # التحقق من الصفوف المفقودة
        print(f"\n=== الصفوف المفقودة ===")
        missing_rows = df[df['id'].isna() | df['specification'].isna()]
        print(f"عدد الصفوف المفقودة: {len(missing_rows)}")
        
        if len(missing_rows) > 0:
            print(f"\nأمثلة على الصفوف المفقودة:")
            for i, (_, row) in enumerate(missing_rows.head(5).iterrows()):
                print(f"  {i+1}. ID: {row['id']}, Spec: {str(row['specification'])[:50]}...")
        
        return {
            'total_rows': len(df),
            'valid_ids': valid_ids,
            'valid_specs': valid_specs,
            'both_valid': len(both_valid),
            'valid_criteria': len(valid_criteria)
        }
        
    except Exception as e:
        print(f"خطأ في قراءة ملف Excel: {e}")
        return None

def fix_criteria_extraction():
    """إصلاح استخراج المعايير"""
    try:
        # قراءة ملف Excel
        df = pd.read_excel('ndmo_interactive_enhanced.xlsx')
        
        # تنظيم المعايير حسب المجال
        domain_names = {
            'BIA': 'Business Intelligence and Analytics',
            'DAM': 'Data Architecture and Modelling',
            'DC': 'Data Classification',
            'DCM': 'Data Catalog and Metadata',
            'DG': 'Data Governance',
            'DO': 'Data Operations',
            'DQ': 'Data Quality',
            'DSP': 'Data Security and Protection',
            'PDP': 'Personal Data Protection',
            'DSI': 'Data Sharing and Interoperability',
            'DVR': 'Data Value Realization',
            'OD': 'Open Data',
            'FOI': 'Freedom of Information',
            'RMDM': 'Reference and Master Data Management',
            'MCM': 'Metadata and Content Management',
            'RMD': 'Reference and Master Data',
            'DCL': 'Data Classification',
            'SP': 'Special Projects'
        }
        
        organized_criteria = {}
        total_criteria = 0
        
        # معالجة جميع الصفوف
        for _, row in df.iterrows():
            criterion_id = row.get('id', '')
            domain_code = row.get('domain', '')
            name = row.get('name', '')
            control = row.get('control', '')
            specification = row.get('specification', '')
            priority = row.get('priority', 'P3')
            
            # إذا كان هناك id، نستخرجه حتى لو كان specification فارغ
            if criterion_id and domain_code:
                # تنظيف النصوص
                name = str(name) if pd.notna(name) else ""
                control = str(control) if pd.notna(control) else ""
                specification = str(specification) if pd.notna(specification) else ""
                
                # إنشاء اسم كامل للمعيار
                full_name = f"{criterion_id} - {name} {control}".strip()
                
                # تحويل رمز المجال إلى اسم كامل
                domain_name = domain_names.get(domain_code, domain_code)
                
                if domain_name not in organized_criteria:
                    organized_criteria[domain_name] = {}
                
                # إنشاء وصف كامل
                if specification and specification.strip():
                    full_description = f"{specification} - {priority}"
                else:
                    full_description = f"Specification for {criterion_id} - {priority}"
                
                organized_criteria[domain_name][full_name] = full_description
                total_criteria += 1
        
        # إنشاء الملف
        with open('all_criteria_fixed.py', 'w', encoding='utf-8') as f:
            f.write("# جميع المعايير المستخرجة من ملف ndmo_interactive_enhanced.xlsx (مصحح)\n")
            f.write("GOVERNANCE_CRITERIA = {\n")
            
            for domain, criteria_dict in organized_criteria.items():
                f.write(f"    '{domain}': {{\n")
                for criterion_name, description in criteria_dict.items():
                    # تنظيف النص
                    description = description.replace("'", "\\'").replace('"', '\\"')
                    criterion_name = criterion_name.replace("'", "\\'").replace('"', '\\"')
                    f.write(f"        '{criterion_name}': '{description}',\n")
                f.write("    },\n")
            
            f.write("}\n")
        
        print(f"\nتم إنشاء ملف all_criteria_fixed.py بنجاح!")
        print(f"إجمالي المعايير: {total_criteria}")
        
        # طباعة إحصائيات مفصلة
        print(f"\n=== إحصائيات المعايير ===")
        for domain, criteria_dict in organized_criteria.items():
            print(f"{domain}: {len(criteria_dict)} معيار")
        
        return organized_criteria
        
    except Exception as e:
        print(f"خطأ في إصلاح استخراج المعايير: {e}")
        return None

if __name__ == "__main__":
    print("=== التحقق من عمودي id و specification ===\n")
    
    # التحقق من الأعمدة
    result = check_excel_columns()
    
    if result:
        print(f"\n=== ملخص النتائج ===")
        print(f"إجمالي الصفوف: {result['total_rows']}")
        print(f"صفوف مع id صحيح: {result['valid_ids']}")
        print(f"صفوف مع specification صحيح: {result['valid_specs']}")
        print(f"صفوف مع كليهما صحيحين: {result['both_valid']}")
        print(f"معايير بصيغة صحيحة: {result['valid_criteria']}")
        
        # إصلاح الاستخراج
        print(f"\n=== إصلاح استخراج المعايير ===")
        fix_criteria_extraction() 