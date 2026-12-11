# Scan passivo OWASP ZAP - Customer Support Intent API (TP3)

ZAP by [Checkmarx](https://checkmarx.com/).


## Summary of Alerts

| Risk Level | Number of Alerts |
| --- | --- |
| High | 0 |
| Medium | 0 |
| Low | 0 |
| Informational | 2 |




## Insights

| Level | Reason | Site | Description | Statistic |
| --- | --- | --- | --- | --- |
| Info | Informational | http://tp3-api:8000 | Percentage of responses with status code 2xx | 31 % |
| Info | Informational | http://tp3-api:8000 | Percentage of responses with status code 4xx | 68 % |
| Info | Informational | http://tp3-api:8000 | Percentage of endpoints with content type application/json | 88 % |
| Info | Informational | http://tp3-api:8000 | Percentage of endpoints with content type text/html | 5 % |
| Info | Informational | http://tp3-api:8000 | Percentage of endpoints with content type text/javascript | 5 % |
| Info | Informational | http://tp3-api:8000 | Percentage of endpoints with method GET | 82 % |
| Info | Informational | http://tp3-api:8000 | Percentage of endpoints with method POST | 17 % |
| Info | Informational | http://tp3-api:8000 | Count of total endpoints | 17    |
| Info | Informational | http://tp3-api:8000 | Percentage of slow responses | 2 % |







## Alerts

| Name | Risk Level | Number of Instances |
| --- | --- | --- |
| Authentication Request Identified | Informational | 2 |
| Modern Web Application | Informational | 1 |




## Alert Detail



### [ Authentication Request Identified ](https://www.zaproxy.org/docs/alerts/10111/)



##### Informational (Low)

### Description

The given request has been identified as an authentication request. The 'Other Info' field contains a set of key=value lines which identify any relevant fields. If the request is in a context which has an Authentication Method set to "Auto-Detect" then this rule will change the authentication to match the request identified.

* URL: http://tp3-api:8000/auth/token
  * Node Name: `http://tp3-api:8000/auth/token ()(client_id,client_secret,grant_type,password,scope,username)`
  * Method: `POST`
  * Parameter: `username`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `userParam=username
userValue=username
passwordParam=password`
* URL: http://tp3-api:8000/auth/token
  * Node Name: `http://tp3-api:8000/auth/token ()(password,username)`
  * Method: `POST`
  * Parameter: `username`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `userParam=username
userValue=analista
passwordParam=password`


Instances: 2

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/)



#### Source ID: 3

### [ Modern Web Application ](https://www.zaproxy.org/docs/alerts/10109/)



##### Informational (Medium)

### Description

The application appears to be a modern web application. If you need to explore it automatically then the Client Spider may well be more effective than the standard one.

* URL: http://tp3-api:8000/docs
  * Node Name: `http://tp3-api:8000/docs`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `<script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.36.0/swagger-ui-bundle.js" integrity="sha384-fUpRgC19yPykTqzdrUbdAg8NTiu16NEKf9U12J+IJWCg8/1mEI8f2+PEIz60Wyd+" crossorigin="anonymous" referrerpolicy="no-referrer"></script>`
  * Other Info: `No links have been found while there are scripts, which is an indication that this is a modern web application.`


Instances: 1

### Solution

This is an informational alert and so no changes are required.

### Reference




#### Source ID: 3


