#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from simple_criteria import GOVERNANCE_CRITERIA

def test_simple_criteria():
    """اختبار الملف الجديد"""
    print("=== اختبار ملف المعايير الجديد ===\n")
    
    # حساب إجمالي المعايير
    total_criteria = 0
    
    for domain, criteria_dict in GOVERNANCE_CRITERIA.items():
        domain_count = len(criteria_dict)
        total_criteria += domain_count
        print(f"{domain}: {domain_count} معيار")
    
    print(f"\nإجمالي المعايير في الملف: {total_criteria}")
    
    # عرض بعض الأمثلة
    print(f"\n=== أمثلة على المعايير ===")
    for domain, criteria_dict in list(GOVERNANCE_CRITERIA.items())[:3]:
        print(f"\n{domain}:")
        for criterion_name, description in list(criteria_dict.items())[:2]:
            print(f"  - {criterion_name}")
            print(f"    {description[:100]}...")
    
    print(f"\n✅ تم اختبار الملف بنجاح!")
    print(f"🎯 إجمالي المعايير: {total_criteria}")
    print("🌐 يمكنك تشغيل التطبيق الآن")

if __name__ == "__main__":
    test_simple_criteria() 