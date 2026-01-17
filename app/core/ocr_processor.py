"""
OCR and NLP processing for medical reports
"""
import pytesseract
from PIL import Image
from pdf2image import convert_from_path
import re
from typing import Dict, List, Optional
from datetime import datetime
import json
from app.config import settings

# Configure Tesseract path if needed
if settings.tesseract_cmd:
    pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd


class MedicalReportProcessor:
    """Process medical reports using OCR and NLP"""
    
    def __init__(self):
        self.blood_groups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
        self.common_diseases = [
            'diabetes', 'hypertension', 'asthma', 'arthritis', 'heart disease',
            'covid', 'fever', 'infection', 'pneumonia', 'bronchitis'
        ]
        self.medicine_patterns = [
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(\d+\s*(?:mg|ml|g|tablet|tab|cap))',
            r'(\d+\s*(?:mg|ml|g))\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        ]
    
    def extract_text_from_image(self, image_path: str) -> str:
        """Extract text from image using OCR"""
        try:
            image = Image.open(image_path)
            text = pytesseract.image_to_string(image)
            return text
        except Exception as e:
            raise Exception(f"OCR processing failed: {str(e)}")
    
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from PDF using OCR"""
        try:
            images = convert_from_path(pdf_path)
            text = ""
            for image in images:
                text += pytesseract.image_to_string(image) + "\n"
            return text
        except Exception as e:
            raise Exception(f"PDF processing failed: {str(e)}")
    
    def extract_patient_name(self, text: str) -> Optional[str]:
        """Extract patient name from text"""
        patterns = [
            r'Patient\s+Name[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
            r'Name[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
            r'([A-Z][a-z]+\s+[A-Z][a-z]+)',  # Simple name pattern
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None
    
    def extract_age(self, text: str) -> Optional[int]:
        """Extract age from text"""
        patterns = [
            r'Age[:\s]+(\d+)',
            r'(\d+)\s+years?\s+old',
            r'Age\s+(\d+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return int(match.group(1))
                except:
                    continue
        return None
    
    def extract_date_of_birth(self, text: str) -> Optional[datetime]:
        """Extract date of birth from text"""
        patterns = [
            r'DOB[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'Date\s+of\s+Birth[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'Birth\s+Date[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    date_str = match.group(1)
                    # Try different date formats
                    for fmt in ['%d/%m/%Y', '%d-%m-%Y', '%m/%d/%Y', '%Y-%m-%d']:
                        try:
                            return datetime.strptime(date_str, fmt)
                        except:
                            continue
                except:
                    continue
        return None
    
    def extract_blood_group(self, text: str) -> Optional[str]:
        """Extract blood group from text"""
        patterns = [
            r'Blood\s+Group[:\s]+([ABO][+-])',
            r'Blood\s+Type[:\s]+([ABO][+-])',
            r'\b([ABO][+-])\b',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                bg = match.group(1).upper()
                if bg in self.blood_groups:
                    return bg
        return None
    
    def extract_disease(self, text: str) -> Optional[str]:
        """Extract disease/diagnosis from text"""
        text_lower = text.lower()
        for disease in self.common_diseases:
            if disease in text_lower:
                return disease.title()
        
        # Try pattern matching
        patterns = [
            r'Diagnosis[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
            r'Disease[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
            r'Condition[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None
    
    def extract_blood_pressure(self, text: str) -> Optional[str]:
        """Extract blood pressure from text"""
        pattern = r'BP[:\s]+(\d{2,3}/\d{2,3})|Blood\s+Pressure[:\s]+(\d{2,3}/\d{2,3})|(\d{2,3}/\d{2,3})\s+mmHg'
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1) or match.group(2) or match.group(3)
        return None
    
    def extract_heart_rate(self, text: str) -> Optional[int]:
        """Extract heart rate from text"""
        patterns = [
            r'Heart\s+Rate[:\s]+(\d+)',
            r'HR[:\s]+(\d+)',
            r'Pulse[:\s]+(\d+)',
            r'(\d+)\s+bpm',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return int(match.group(1))
                except:
                    continue
        return None
    
    def extract_medicines(self, text: str) -> List[Dict]:
        """Extract prescribed medicines from text"""
        medicines = []
        
        # Look for medicine sections
        medicine_sections = re.findall(
            r'(?:Medication|Medicine|Prescription|Drug)[:\s]+(.*?)(?:\n\n|\n[A-Z]|$)',
            text,
            re.IGNORECASE | re.DOTALL
        )
        
        for section in medicine_sections:
            # Try different patterns
            for pattern in self.medicine_patterns:
                matches = re.finditer(pattern, section)
                for match in matches:
                    medicine_name = match.group(1) if len(match.groups()) >= 1 else None
                    dosage = match.group(2) if len(match.groups()) >= 2 else None
                    
                    if medicine_name and dosage:
                        # Try to extract frequency
                        frequency = self._extract_frequency(section, medicine_name)
                        medicines.append({
                            "name": medicine_name.strip(),
                            "dosage": dosage.strip(),
                            "frequency": frequency
                        })
        
        # Remove duplicates
        seen = set()
        unique_medicines = []
        for med in medicines:
            key = (med["name"].lower(), med["dosage"].lower())
            if key not in seen:
                seen.add(key)
                unique_medicines.append(med)
        
        return unique_medicines
    
    def _extract_frequency(self, text: str, medicine_name: str) -> str:
        """Extract frequency for a specific medicine"""
        # Find text near the medicine name
        pattern = rf'{re.escape(medicine_name)}.*?(?:(\d+\s+times?\s+(?:daily|a\s+day))|(once|twice|thrice)\s+(?:daily|a\s+day)|(\d+x\s+day))'
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1) or match.group(2) or match.group(3) or "once daily"
        return "once daily"
    
    def process_report(self, file_path: str, file_type: str) -> Dict:
        """Process a medical report file and extract structured data"""
        # Extract text
        if file_type.lower() == "pdf":
            text = self.extract_text_from_pdf(file_path)
        else:
            text = self.extract_text_from_image(file_path)
        
        # Extract structured data
        extracted_data = {
            "patient_name": self.extract_patient_name(text),
            "age": self.extract_age(text),
            "date_of_birth": self.extract_date_of_birth(text),
            "blood_group": self.extract_blood_group(text),
            "disease": self.extract_disease(text),
            "blood_pressure": self.extract_blood_pressure(text),
            "heart_rate": self.extract_heart_rate(text),
            "prescribed_medicines": self.extract_medicines(text),
        }
        
        return {
            "ocr_text": text,
            "extracted_data": extracted_data
        }

