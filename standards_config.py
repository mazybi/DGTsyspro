#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
from pathlib import Path

# الإعدادات الأساسية
ORIGINAL_COUNT = 367
UNIQUE_JSON_PATH = "ndmo_standards_unique.json"
PRIMARY_KEY = "id"

def load_unique_standards(path: str = UNIQUE_JSON_PATH) -> list:
    """تحميل المعايير الفريدة"""
    if not Path(path).exists():
        raise FileNotFoundError("Missing file: " + path)
    
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # تأكيد التفريد حسب id
    seen = set()
    unique = []
    for item in data:
        key = item.get(PRIMARY_KEY, "")
        if key and key not in seen:
            seen.add(key)
            unique.append(item)
    
    return unique

def get_stats():
    """الحصول على الإحصائيات"""
    unique = load_unique_standards()
    return {
        "original_count": ORIGINAL_COUNT,
        "unique_count": len(unique),
        "duplicates_removed": ORIGINAL_COUNT - len(unique)
    }

def get_criteria_by_domain():
    """الحصول على المعايير مصنفة حسب الفئة"""
    unique_standards = load_unique_standards()
    
    # تجميع المعايير حسب الفئة
    criteria_by_domain = {}
    for item in unique_standards:
        domain = item.get('domain', 'Unknown')
        if domain not in criteria_by_domain:
            criteria_by_domain[domain] = {}
        
        # إنشاء اسم المعيار
        criterion_name = f"{item.get('id', '')} - {item.get('name', '')}"
        specification = item.get('specification', '')
        
        criteria_by_domain[domain][criterion_name] = specification
    
    return criteria_by_domain

def get_domain_names():
    """الحصول على أسماء الفئات"""
    unique_standards = load_unique_standards()
    domains = set()
    
    for item in unique_standards:
        domain = item.get('domain', 'Unknown')
        domains.add(domain)
    
    return sorted(list(domains))

def get_criteria_count_by_domain():
    """الحصول على عدد المعايير لكل فئة"""
    unique_standards = load_unique_standards()
    domain_counts = {}
    
    for item in unique_standards:
        domain = item.get('domain', 'Unknown')
        if domain not in domain_counts:
            domain_counts[domain] = 0
        domain_counts[domain] += 1
    
    return domain_counts

# اختبار الوظائف
if __name__ == "__main__":
    print("=== اختبار إعدادات المعايير ===\n")
    
    try:
        # اختبار تحميل المعايير
        unique_standards = load_unique_standards()
        print(f"✅ تم تحميل {len(unique_standards)} معيار فريد")
        
        # اختبار الإحصائيات
        stats = get_stats()
        print(f"📊 الإحصائيات:")
        print(f"   • العدد الأصلي: {stats['original_count']}")
        print(f"   • العدد الفريد: {stats['unique_count']}")
        print(f"   • المكررات المحذوفة: {stats['duplicates_removed']}")
        
        # اختبار الفئات
        domains = get_domain_names()
        print(f"📋 الفئات المتاحة ({len(domains)} فئة):")
        for domain in domains:
            print(f"   • {domain}")
        
        # اختبار عدد المعايير لكل فئة
        domain_counts = get_criteria_count_by_domain()
        print(f"\n📈 عدد المعايير لكل فئة:")
        for domain, count in sorted(domain_counts.items()):
            print(f"   • {domain}: {count} معيار")
        
        print(f"\n🎯 جميع الاختبارات نجحت!")
        
    except Exception as e:
        print(f"❌ خطأ: {e}") 