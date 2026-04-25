# Servicio de integración con Gemini (usando nuevo SDK google-genai)
from google import genai
from typing import Optional, Dict, Any, List
from config import GEMINI_API_KEY


class GeminiService:
    def __init__(self):
        if GEMINI_API_KEY:
            # El nuevo SDK usa Client() que toma la API key de GEMINI_API_KEY env var
            self.client = genai.Client(api_key=GEMINI_API_KEY)
            self._configured = True
        else:
            self._configured = False

    def is_configured(self) -> bool:
        """Verifica si Gemini está configurado correctamente"""
        return self._configured

    async def generate_story(self, prompt: str) -> Optional[Dict[str, Any]]:
        """
        Genera un cuento usando Gemini 2.5 Pro, esperando un JSON con título y contenido.
        Retorna {'title': '...', 'content': '...'} o None si falla.
        """
        if not self._configured:
            raise ValueError("Gemini API no está configurada. Verifica GEMINI_API_KEY.")
        
        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-pro',
                contents=prompt
            )
            
            response_text = response.text.strip()
            print(f"[gemini_service] 📝 Respuesta cruda de Gemini (story): {response_text[:200]}...")
            
            # Remover bloques de markdown si existen
            import re
            import json
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                response_text = json_match.group(1)
            
            story_data = json.loads(response_text)
            
            if "title" not in story_data or "content" not in story_data:
                print(f"Error: La respuesta JSON no contiene las claves 'title' o 'content'.")
                return None
            
            print(f"[gemini_service] ✅ JSON de cuento parseado correctamente")
            return {"title": story_data["title"], "content": story_data["content"]}
            
        except json.JSONDecodeError as e:
            print(f"Error parseando JSON de cuento: {e}")
            print(f"Respuesta recibida: {response_text[:500]}")
            return None
        except Exception as e:
            print(f"Error generando cuento: {e}")
            return None

    async def generate_storybook(
        self,
        *,
        theme: str,
        main_character: str,
        supporting_characters: Optional[List[str]] = None,
        moral_lesson: Optional[str] = None,
        special_elements: Optional[str] = None,
        target_age: int = 3,
    ) -> Optional[Dict[str, Any]]:
        """Genera un libro infantil estructurado (10 páginas: portada + 9 páginas)."""
        if not self._configured:
            raise ValueError("Gemini API no está configurada. Verifica GEMINI_API_KEY.")

        supporting = ", ".join(supporting_characters or []) or "ninguno"
        moral = moral_lesson or "compartir y cuidar"
        specials = special_elements or "ninguno"

        storybook_prompt = f"""
Eres autor e ilustrador de cuentos para niños de 2-4 años.

Devuelve SOLO JSON válido (sin markdown) con esta estructura exacta:
{{
  "title": "...",
  "coverDescription": "...",
  "pages": [
    {{
      "pageNumber": 1,
      "text": "máx 30 palabras, frases simples",
      "imageDescription": "80-160 palabras, visual y concreta, sin texto en imagen",
      "goal": "inicio|avance|resolucion|final"
    }}
  ]
}}

REGLAS OBLIGATORIAS:
- Exactamente 9 páginas en pages (la portada va fuera)
- Libro total: 10 páginas (1 portada + 9 historia)
- Cada "text" con 1-2 frases, máximo 30 palabras
- Lenguaje ultra simple para 2-4 años
- Una sola historia cerrada, sin subtramas
- Tono seguro, cálido y positivo
- Evita miedo, violencia, tristeza intensa o conflicto complejo

BRIEF:
- Tema: {theme}
- Protagonista: {main_character}
- Personajes secundarios: {supporting}
- Lección suave: {moral}
- Elementos especiales: {specials}
- Edad objetivo: {target_age}
"""

        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-pro',
                contents=storybook_prompt
            )
            response_text = response.text.strip()
            print(f"[gemini_service] 📘 Respuesta cruda de Gemini (storybook): {response_text[:200]}...")

            import re
            import json

            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                response_text = json_match.group(1)

            storybook_data = json.loads(response_text)
            if "title" not in storybook_data or "pages" not in storybook_data:
                print("[gemini_service] ❌ JSON storybook sin claves mínimas")
                return None
            return storybook_data
        except Exception as e:
            print(f"Error generando storybook: {e}")
            return None

    async def generate_critique(self, story_content: str) -> Optional[Dict[str, Any]]:
        """Genera una crítica del cuento usando Gemini 2.5 Pro"""
        if not self._configured:
            raise ValueError("Gemini API no está configurada. Verifica GEMINI_API_KEY.")
        
        critique_prompt = f"""
        Analiza este cuento infantil y proporciona una crítica estructurada en formato JSON:

        CUENTO A ANALIZAR:
        {story_content}

        Proporciona tu respuesta en este formato JSON exacto:
        {{
            "evaluation": {{
                "score_coherence": [1-10],
                "score_pacing": [1-10], 
                "score_age_appropriateness": [1-10],
                "overall_score": [promedio de las anteriores]
            }},
            "feedback": {{
                "strengths": ["fortaleza 1", "fortaleza 2", ...],
                "areas_for_improvement": ["área de mejora 1", "área de mejora 2", ...],
                "actionable_lesson": "Lección específica y accionable para el próximo cuento"
            }}
        }}
        
        Evalúa considerando que es para niños de 2-6 años, debe tener coherencia narrativa, buen ritmo, y seguir los principios de "Cuentos para Crecer".
        """
        
        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-pro',
                contents=critique_prompt
            )
            
            # Limpiar respuesta (puede venir con markdown ```json...```)
            import json
            import re
            
            response_text = response.text.strip()
            print(f"[gemini_service] 📝 Respuesta cruda de Gemini: {response_text[:200]}...")
            
            # Remover bloques de markdown si existen
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                response_text = json_match.group(1)
            
            # Parsear JSON
            critique_data = json.loads(response_text)
            print(f"[gemini_service] ✅ JSON parseado correctamente")
            return critique_data
            
        except json.JSONDecodeError as e:
            print(f"Error parseando JSON de crítica: {e}")
            print(f"Respuesta recibida: {response.text[:500]}")
            return None
        except Exception as e:
            print(f"Error generando crítica: {e}")
            return None

    async def generate_illustration_template(self, story_content: str, story_title: str) -> Optional[Dict[str, Any]]:
        """Genera plantilla JSON para ilustraciones basada en el cuento"""
        if not self._configured:
            raise ValueError("Gemini API no está configurada. Verifica GEMINI_API_KEY.")
        
        template_prompt = f"""
        Genera una plantilla JSON para crear ilustraciones de este cuento infantil.

        TÍTULO: {story_title}
        CUENTO:
        {story_content}

        Crea un JSON con esta estructura exacta:
        {{
            "cuento_metadata": {{
                "titulo": "{story_title}",
                "formato": "Página Única (Canva Ready)",
                "estilo_visual": "Minimalismo infantil, trazo suave, estilo editorial premiado",
                "configuracion_color": {{
                    "fondo_canva": "#F8F9FA",
                    "primario_personaje": "[color hex basado en personaje principal]",
                    "secundario_detalles": "#2A4759",
                    "terciario_naturaleza": "#3B8C88"
                }}
            }},
            "composicion_diseno": {{
                "ilustraciones_superiores": {{
                    "tipo": "Cabecera / Trio de iconos decorativos",
                    "estilo": "Tres elementos individuales, diseño plano, colores de la paleta",
                    "iconos": [
                        {{
                            "elemento": "Icono 1: [elemento clave del cuento]",
                            "prompt_ia": "Minimalist children's book icon, [descripción detallada], soft digital style, isolated on white background, flat design --no shadows"
                        }},
                        {{
                            "elemento": "Icono 2: [segundo elemento]",
                            "prompt_ia": "Minimalist children's book icon, [descripción], isolated on white background, flat design"
                        }},
                        {{
                            "elemento": "Icono 3: [tercer elemento]",
                            "prompt_ia": "Minimalist children's book icon, [descripción], isolated on white background, flat design"
                        }}
                    ]
                }},
                "ilustracion_principal": {{
                    "tipo": "Escena de acción central/inferior",
                    "descripcion": "[Descripción de la escena principal del cuento]",
                    "instruccion_ia": "Main children's book illustration, [descripción detallada de personajes y acción], warm expression, isolated on white background, high quality watercolor texture --no background"
                }},
                "paleta_tipografica_sugerida": {{
                    "titulos": "[color para títulos]",
                    "cuerpo_texto": "#2A4759",
                    "destacados": "#3B8C88"
                }}
            }}
        }}

        IMPORTANTE: 
        - Los prompts de IA deben ser EN INGLÉS y muy descriptivos
        - Incluye detalles de color usando la paleta definida
        - Los iconos deben representar 3 elementos clave del cuento
        - La ilustración principal debe capturar el momento culminante
        - Usa el estilo "minimalist children's book" en todos los prompts
        """
        
        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-pro',
                contents=template_prompt
            )
            
            import json
            import re
            
            response_text = response.text.strip()
            print(f"[gemini_service] 🎨 Generando plantilla de ilustraciones...")
            
            # Remover bloques de markdown si existen
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                response_text = json_match.group(1)
            
            template_data = json.loads(response_text)
            print(f"[gemini_service] ✅ Plantilla de ilustraciones generada")
            return template_data
            
        except json.JSONDecodeError as e:
            print(f"Error parseando JSON de plantilla: {e}")
            print(f"Respuesta recibida: {response.text[:500]}")
            return None
        except Exception as e:
            print(f"Error generando plantilla de ilustraciones: {e}")
            return None

    async def generate_embedding(self, text: str) -> Optional[list]:
        """Genera embedding de un texto"""
        if not self._configured:
            raise ValueError("Gemini API no está configurada. Verifica GEMINI_API_KEY.")
        
        try:
            # Nuevo SDK usa el método embed_content desde el cliente
            # IMPORTANTE: El parámetro es 'contents' (plural), no 'content'
            result = self.client.models.embed_content(
                model="models/gemini-embedding-001",
                contents=text
            )
            # Log más conciso para el embedding
            embedding_values = result.embeddings[0].values
            print(f"[gemini_service] 📊 Embedding generado (primeros 5 valores: {embedding_values[:5]})")
            return embedding_values
        except Exception as e:
            import traceback
            print(f"Error generando embedding: {e}")
            print(f"Traceback detallado:\n{traceback.format_exc()}")
            return None



    async def synthesize_lessons(self, critiques_data: list) -> Optional[Dict[str, Any]]:
        """
        Sintetiza lecciones aprendidas de un lote de críticas usando Gemini.
        
        Args:
            critiques_data: Lista de diccionarios con críticas (id, story_id, critique_text, score)
        
        Returns:
            Diccionario con lecciones sintetizadas en formato estructurado
        """
        if not self._configured:
            raise ValueError("Gemini API no está configurada. Verifica GEMINI_API_KEY.")
        
        if not critiques_data or len(critiques_data) == 0:
            return None
        
        # Formatear críticas para el prompt
        critiques_summary = []
        for i, critique in enumerate(critiques_data, 1):
            critiques_summary.append(f"""
Crítica #{i} (Story ID: {critique.get('story_id', 'unknown')}):
Score: {critique.get('score', 'N/A')}/10
Contenido: {critique.get('critique_text', 'N/A')}
""")
        
        synthesis_prompt = f"""
Eres un experto en narrativa infantil analizando un lote de {len(critiques_data)} críticas recientes de cuentos.

Tu tarea es identificar PATRONES RECURRENTES y extraer lecciones ACCIONABLES para mejorar futuros cuentos.

CRÍTICAS A ANALIZAR:
{"".join(critiques_summary)}

Genera una síntesis en formato JSON con esta estructura:

{{
  "synthesis_summary": "Resumen de 2-3 líneas sobre los patrones encontrados",
  "lessons_learned": [
    {{
      "insight": "Descripción clara y específica de la lección aprendida",
      "category": "pacing|language_choice|narrative_structure|character_development|emotional_impact",
      "priority": "high|medium|low",
      "actionable_guidance": "Consejo concreto para aplicar en el próximo cuento",
      "supporting_evidence": "Referencia específica de las críticas que sustentan esto"
    }}
  ],
  "style_adjustments": {{
    "strengths_to_maintain": ["fortaleza 1", "fortaleza 2", ...],
    "areas_to_improve": ["área 1", "área 2", ...],
    "new_constraints": ["restricción opcional nueva si es necesario"],
    "suggested_focus": "Enfoque principal para los próximos 5 cuentos"
  }},
  "meta_insights": {{
    "avg_score_trend": "up|down|stable",
    "most_common_issue": "categoría más problemática",
    "strongest_aspect": "categoría mejor evaluada"
  }}
}}

IMPORTANTE:
- Identifica patrones que aparecen en MÚLTIPLES críticas
- Las lecciones deben ser ESPECÍFICAS y ACCIONABLES
- Prioriza "high" solo si el patrón es crítico y recurrente
- Mantén un tono constructivo y enfocado en mejora continua
"""
        
        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-pro',
                contents=synthesis_prompt
            )
            
            import json
            import re
            
            response_text = response.text.strip()
            print(f"[gemini_service] 🧠 Sintetizando lecciones de {len(critiques_data)} críticas...")
            
            # Remover bloques de markdown si existen
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                response_text = json_match.group(1)
            
            # Parsear JSON
            synthesis_data = json.loads(response_text)
            print(f"[gemini_service] ✅ Síntesis completada: {len(synthesis_data.get('lessons_learned', []))} lecciones")
            return synthesis_data
            
        except json.JSONDecodeError as e:
            print(f"Error parseando JSON de síntesis: {e}")
            print(f"Respuesta recibida: {response.text[:500]}")
            return None
        except Exception as e:
            print(f"Error en síntesis de lecciones: {e}")
            return None


# Instancia singleton
gemini_service = GeminiService()
