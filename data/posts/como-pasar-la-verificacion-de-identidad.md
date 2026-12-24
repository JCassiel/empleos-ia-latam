---
title: "Cómo pasar la verificación de identidad en las plataformas de IA"
slug: "como-pasar-la-verificacion-de-identidad"
description: "Qué es la verificación de identidad (Persona, documento oficial, SMS), qué plataformas la piden y cómo prepararte para no quedarte bloqueado a medio registro."
date: 2026-12-01
author: Cassiel
platform: null
tags: ["verificación", "identidad", "guía"]
image: "como-pasar-la-verificacion-de-identidad.jpg"
image_alt: "Huellas dactilares sobre un documento oficial"
image_credit: "cottonbro studio / Pexels"
deck: "Tener a mano el documento correcto y revisar tus datos evita repetir pasos a ciegas."
key_points: ["Comprueba qué documentos acepta tu plataforma.", "Revisa que los datos de la cuenta coincidan con tu identificación.", "Si falla, consulta el motivo antes de volver a intentar."]
---

Casi todas las plataformas de entrenamiento de IA te piden verificar quién eres antes de dejarte trabajar. No es desconfianza contigo: es como evitan cuentas duplicadas, bots y gente que cobra por trabajo que no hizo. El problema es que si la verificación falla, algunas plataformas te bloquean la cuenta y el arreglo es lento. Esta guía explica qué te van a pedir, en qué plataformas, y cómo hacerlo bien a la primera.

## Qué te piden, según la plataforma

| Plataforma | Qué pide |
|---|---|
| Alignerr | Verificación de identidad con Persona (documento + selfie) |
| RemoExperts | Verificación de identidad con Persona, después de su examen de entrada |
| Terac | Verificación por SMS y firma de contrato antes de empezar |
| OneForma | Verificación del correo electrónico |
| Mercor | Sin verificación de identidad para las postulaciones de un clic |

Persona es un servicio externo que usan varias plataformas: te pide una foto de tu documento oficial y una selfie, y compara que seas la misma persona. No es la plataforma la que decide: es el sistema automático de Persona el que aprueba o rechaza.

## Antes de empezar: ten esto listo

- **Documento oficial vigente.** INE o pasaporte. Ten los dos a la mano por si el primero no pasa.
- **El mismo nombre en todos lados.** El nombre de tu documento tiene que coincidir exactamente con el de tu perfil, tu correo y tu método de cobro. Un segundo nombre o apellido que falte o sobre es motivo de rechazo.
- **Buena luz y fondo neutro.** Hazlo de día, frente a una pared clara, sin gorra ni lentes oscuros.
- **Foto nítida del documento.** Sin reflejos, sin sombras, con las cuatro esquinas visibles. No le tomes foto a una foto ni a la pantalla: usa el documento físico.
- **Teléfono con SMS activo.** Terac verifica por SMS antes de dejarte avanzar; si tu número no recibe mensajes, el registro se atora ahí.

## Si la verificación falla, no insistas a ciegas

A mí me pasó en Aligned Labs: la revisión automática no pudo completar la verificación con mi credencial de elector y la cuenta quedó bloqueada. La página indica contactar a soporte, y eso es lo que hay que hacer: escribirles, explicar qué documento usaste y pedir revisión manual. Lo que no hay que hacer es crear otra cuenta para intentarlo de nuevo: eso sí te puede dejar fuera para siempre.

Si el sistema te rechaza el documento, prueba primero con el otro documento (si usaste INE, prueba con pasaporte, o al revés), con mejor luz y con el documento bien apoyado. Si el segundo intento también falla, escribe a soporte con captura del error.

## Checklist antes de verificarte

- **Documento vigente y sin daños.** Si tu INE está vencida o rota, saca otra antes de empezar.
- **Nombre idéntico en perfil, documento y cobro.** Revisa tildes y segundos nombres.
- **Luz natural, fondo claro, sin gorra ni lentes.**
- **Documento físico, no foto de foto ni de pantalla.**
- **Si falla dos veces, a soporte.** No crees otra cuenta.

La verificación es un trámite, no una entrevista: con el documento correcto y una foto decente, se aprueba en minutos. Donde más gente se atora es en lo básico: nombre distinto al del perfil o foto del documento con reflejo. Revísalo antes de enviar y te ahorras semanas de espera.

## Fuentes

- Alignerr (verificación de identidad con Persona) y RemoExperts (Persona tras el examen): datos del sitio, `data/platforms.json`.
- Terac (SMS y contrato): datos del sitio, `data/platforms.json`.
- Experiencia con Aligned Labs (verificación automática no completada con credencial de elector, cuenta bloqueada, contacto con soporte): experiencia propia.
