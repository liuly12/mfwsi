Requests map one-to-one onto the input and output attributes they serve. A `Request` object encapsulates everything a node needs to send or enquire: who it's from (`self_attr`), where it's going (`target_attr_handler`), what the data (`info`) and the feedback (`feedback`) are, and how long it's valid (`valid_until`).

```python
@dataclass
class Request:
    """Message payload for inter-module communication."""
    _type: str                 # Request type: 'input_enquire' or 'output_notify'
    self_attr: str             # The sender's attribute that triggered this request
    target_attr_handler: Any   # Tuple of (target_attribute, handler_name) on the receiver side
    valid_until: datetime      # Expiration timestamp for the message
    info: Any = None           # The actual data payload being transmitted
    feedback: Any = None       # The response data returned by the receiver (for enquires)
```
Two types of requests:

| | **input-enquire** | **output-notify** |
|---|---|---|
| Triggered in | *before* the sender runs | *after* the sender runs |
| Intent | update one of my **inputs** from a node | deliver one of my **outputs** to a node |
| Who decides the merge | the receiver just **supplies** the value | the receiver's handler **combines** it |
| Needs to register a handler? | No, with a default general-enquire handler | Yes, with a separate and explicit handler |

To send requests, a module must register **`request_templates`**. This registration defines what requests the module is allowed to send, tying each request to specific input/output attributes. Note that a single attribute can be associated with multiple request generators.

The signature of a `request_template` is defined as follows:

```python
request_template = RequestTemplate(
    request_name: str,               # Unique identifier for this request
    self_attr: str,                  # The module's attribute to send or enquire about
    to_module_type: str,             # The target module class
    distribute_mode: str = 'sequential', # How to handle multiple arcs: 'sequential' or 'parallel'
    preprocessor: Optional[DynamicFunction] = None,  # Transforms the value before sending
    postprocessor: Optional[DynamicFunction] = None, # Processes the returned feedback after receiving
    auxiliary_attrs: List[str] = None, # Extra module attributes required by the processors
    <spec> # different for input-enquire and output-notify
)

# for input-enquire:
# <spec> = enquire_attrs (a tuple of strings to specify exactly which attributes to enquire from the receiver node)
# for output-notify:
# <spec> = target_attr (the exact attribute on the receiver node to notify) and target_handler (the handler name on the receiver node to process the incoming data)
```

A `request_template` may wrap two optional [`DynamicFunction`](handlers.md) processors to handle data transformation:

- **Preprocessor**: Transforms the payload before it is sent. For example, it can aggregate a spatially distributed field into a single scalar value, or format a dictionary into a specific data structure.
- **Postprocessor**: Processes the feedback after the receiver responds. For example, if a receiver only accepts a maximum flow limit, the postprocessor can calculate and redistribute the rejected overflow to update itself.