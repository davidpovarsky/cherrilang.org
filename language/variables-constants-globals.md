---
title: Variables, Constants & Globals
layout: default
parent: Documentation
nav_order: 3
---

# Variables, Constants, & Globals
{: .no_toc }

## Table of contents
{: .no_toc .text-delta }

1. TOC
{:toc}

## Variables

Initialize a variable using the syntax below. Variables work just like they do in Shortcuts. This creates a **Set Variable** action and assigns the value to a **Text** action containing "value".

```cherri-legacy
@identifier = "value"
```
{: .language-cherri }

Variables are not required to be assigned a value:

```cherri-legacy
@identifier
```
{: .language-cherri .no-preview }

Identifiers may include any letter, digit, or underscore. This includes any Unicode letter from any language as well.

### Inline Variables

```cherri-legacy
@text = "value"
@inserted = "Value: {@text}"
```
{: .language-cherri }

### Get Key

```cherri-legacy
@deviceOS = "OS: {Device['OS']}"

@variable = {"Name":"test"}
@getAs = @variable['Name']
```
{: .language-cherri }

### Type Coercion

```cherri-legacy
@text = "five 5"
@number = "Number: {@text.number}"
```
{: .language-cherri }

See [value types](types#value-types) and [content item types](types#content-item-types) for available value types.

Note that you can get a key and also type coerce the value, for example:

```cherri-legacy
@variable = {"n":5}
@getAs = @variable['Name'].number
@number = "Number: {@variable['Name'].number}"
```
{: .language-cherri }

### Variable as a Value

```cherri-legacy
@variable = 5
@ref = @variable
```
{: .language-cherri }

Check the [value types](types#value-types) reference to learn more about variable value types.

## Add to Variables

Add to a variable using the standard `+=` syntax:

### Number Value Modifiers

Increment, decrement, multiply, or divide an existing number variable using the following syntax:

```cherri-legacy
@i = 0

/* Add */
@i += 1

/* Subtract */
@i -= 1

/* Multiply */
@i *= 1

/* Divide */
@i /= 1
```
{: .language-cherri }

### Append Text

Append text to the end of an existing text variable using the following syntax:

```cherri-legacy
@text = "Existing text"
@text += "Additional text"
```
{: .language-cherri }

### Add to Array

Declare an array and use the following syntax to add values to it:

```cherri-legacy
@var = [5, 6]
@var += "test"
@var += 5
@var += {"test": 5}
/* etc... */
```
{: .language-cherri }

## Constants

```cherri-legacy
const immutable = 5
```
{: .language-cherri }

Constants are the implementation of Magic Variables, as they cannot be modified. When referenced, the output of the action assigned to the constant is used (magic variable) instead of inserting a reference to a variable to which the action output has been saved.

```cherri-legacy
const immutable = 5
alert("{immutable}")

@mutable = 5
alert("{@mutable}")
```
{: .language-cherri }

Constants can be used just like variables, except that they cannot be redefined or appended to, or the compiler will throw an error.

Array constants are not allowed, as creating an array value involves adding to a variable, and action outputs cannot be added to. Variable reference constants are also not allowed, as the value of a variable can change.

**It is recommended to use constants when applicable, as it will produce a smaller Shortcut.** See [best practices](best-practices#use-constants).

## Globals

Globals are case-sensitive. In Cherri v2, globals use PascalCase without an `@` prefix.

### Cherri v2.0 Syntax (Recommended)

```cherri
let input = ShortcutInput
let date = CurrentDate
let clipboard = Clipboard
let device = Device
```
{: .no-preview }

In f-strings:

```cherri
let message = f"Received: {ShortcutInput}"
```
{: .no-preview }

> **Naming Rule:**
> - `ShortcutInput` is the correct canonical name (PascalCase, no `@` prefix).
> - `@shortcutInput` is rejected as legacy syntax (`E_LEGACY_SYNTAX`).
> - `shortcutInput` is rejected as an unknown identifier (`E_UNKNOWN_NAME`).

### Legacy Cherri Syntax (`--legacy`)

```cherri-legacy
@input = ShortcutInput
@date = CurrentDate
@clipboard = Clipboard
@device = Device
@shortcutInput = "{ShortcutInput}"
```
{: .language-cherri }

## Ask Each Time

The `Ask` global may be used for an action argument to prompt the user for input, or it can be used in an inline text variable to prompt for input or to complete text.

It cannot be used as a variable value, as there is no criteria for a variable value in Shortcuts to prompt the user; it must be an action argument or an inline variable reference in a string for them to complete or edit.

```cherri-legacy
wait(Ask)
@prompt = "My name is {Ask}"
```
{: .language-cherri }

Keep in mind that Shortcuts may be picky about the usage of this global for an action argument.

### Prompt

The prompt for an `Ask` used for an action argument can be set using the following syntax:

```cherri-legacy
wait(Ask: 'How many seconds?')
```
{: .language-cherri }

## Empty Variables

You can declare a variable without a value:

```cherri-legacy
@emptyVar
@nilVar = nil
```
{: .language-cherri }