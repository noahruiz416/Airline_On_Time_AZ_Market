# Airline_On_Time_AZ_Market

## Summary of Results and Project:

Every month thousands of airline flights are cancelled, rescheduled, or delayed, leading to negative sentiment from consumers, potential losses from cancelled flights and in the worse cases a chain reaction of delayed flights across multiple airports. For a consumer this leads to a negative customer experience and for the airlines themselves, can cause a decrease in customer & brand loyalty.

This poses the question, what can airlines do to predict flight arrival delays? And from there how can airlines use statistical models and data analytics to mitigate potential loss from large delay times.

There are several common factors used to predict airline flight delays. ‘National Air Security Delay’, ‘Carrier Delay’, ‘Weather Delay’, ‘Late Aircraft Delay’ and ‘Security Delay’ tend to be the most prevalent and will be used throughout the following report to predict arrival delays. Alongside these five common factors several other continuous variables will be analyzed to find any potential alternatives to predict arrival delays.

At the end of this report I found that the best model takes in 'Dep Delay', 'Carrier Delay', 'Security Delay', 'NAS Delay' and 'Late Aircraft Delay' as input variables in order to predict 'Arrival Delays'. The model is able to predict with 99.58% test accuracy, airline arrival delay times in 2021 based on a model trained with data raning from 2003 - 2020. The potential applications of the model are vast and can be used on an ad-hoc basis to predict arrival delays, given the neccessary input variables. In the report below a in depth discussion of the methods, data, model techniques and more will follow, ending with recommendations and next steps.

**Note, 2026:** the 99.58% is R², not the share of correct predictions, and the model needs delay causes that are only known after landing. [What the accuracy means](#what-the-accuracy-means) gives the figures for a real forecast.

## Data:

In order to begin this project and create an accurate machine learning model, data was collected from over 33 years. However due to processing constraints and large changes in the airline industry, since 9/11/2002, we restrict our data from 2003 - 2020. Additionally due to a combination of budget and storage constraints, we further constrain the project to flights only originating in Arizona. Specifically the two largest ariports in the state, 'Tuscon Internation Airport' and 'Phoenix Skyharbor Airport'. From here we also narrow our search to flights with "Arrival Delay" greater than 0 minutes. Meaning that there was delay in the given flights arrival. Several factors that may be able to predict arrival delays include National Air Security Delay’, ‘Carrier Delay’, ‘Weather Delay’, ‘Late Aircraft Delay’ and ‘Security Delay’. Additionally, several other factors were tested for predicting arrival delays including ‘Distance’ and ‘Departure Delays’. All 7 of these factors have the potential to predict arrival delays so, various Exploratory Data Analysis techniques and correlation tests were used to find the optimal values to train the model. The data itself was acquired through IBM, who had an aggregated file of about 87 gigabytes, containing airline data from the BTS. In the next section I discuss the cloud tools utilized in the project, in order to harness the large amount of data given.

## Cloud Data Flow Diagram:
This diagram, documents the overall data flow of the project itself. Inclduing data storage, querying and more. Tools utilized throughout the project include google cloud services, google collab and google drive. Additionally tableau was used for data vizualizations and draw.io for process diagramming.

<img width="978" alt="Screen Shot 2022-03-02 at 9 25 22 AM" src="https://user-images.githubusercontent.com/88412646/156405792-b1236458-ad55-4af9-b7af-f6e0752457a4.png">

## Methods:
Various statical methods and machine learning techniques are used through this report to solve the proposed research question. Extensive exploratory data analysis was conducted prior to the use of machine learning modeling, which is covered in depth in the following section. Multivariable regression was the main algorithm used in this report and multiple models were iterated through to find the best fit model. Libraries used include pandas, seaborn and sklearn, for data cleaning, data visualization and model training. Variance inflation factors were used to test for multicollinearity between independent variables. Train / test splits were also used throughout the report, with the purpose of testing our model’s performance. Finally various metric scores were put together to test the performance of our models. Metrics used include root mean squared error, coefficient of determination and more. Interaction terms were also used in various models to tweak performance.

## Exploratory Data Analysis:
Before running any regression model’s extensive exploratory data analysis was conducted to gain knowledge on the shape, distribution, skew, and any possible correlations between variables. First each delay factor was plotted as a probability distribution, with each of the delay factors being highly skewed to the right. This can be interpreted as each of the delay factors having a relatively low amount of actual delay time in minutes, with the occasional flight that may be delayed for an extensive period. In terms of delay times, these results are in favor for the airlines, as we learn that most flights that are delayed are not for extensive or long time periods. There are even some flights which have negative departure delay / arrival delay time, which can be interpreted as a flight leaving early for whatever reason, or it could also be a data entry / data quality issue.

After learning about the distribution of airline delay times, scatterplots were used to find any relationship between the delay variables and arrival delay. The scatterplots used are very important as they give an initial idea of relationships between arrival delay and the delay variables. Out of all the variables “departure delay” had the strongest positive linear relationship with arrival delay. “Late Aircraft Delay” and “Carrier Delay” also shared a moderate positive linear relationship with arrival delay though both variables had high amounts of variation, the shorter “Late Aircraft Delay” or “Carrier Delay” was. The remaining delay variables had very little correlation with arrival delay and showed very little signs of any relationship. Finally, boxplots were used to gain an understanding of the number of outliers in each of the delay variables, with each of the delay variables having a high number of outliers. In particular “Late Aircraft Delay” and “Weather Delay” tended to have the highest number of outliers between the delay variables. Basic time series plot were also used, which show a high correlation between both arrival times and delay times for airlines.

### Charts:
<img width="724" alt="Screen Shot 2022-03-07 at 9 50 56 AM" src="https://user-images.githubusercontent.com/88412646/157089815-b4ffaf60-6cc7-4fc2-86fe-0ea27c0b5dbd.png">

<img width="594" alt="Screen Shot 2022-03-07 at 9 51 56 AM" src="https://user-images.githubusercontent.com/88412646/157089893-3ae2d2d0-b4ee-4f17-830d-1b380f04dce2.png">

<img width="550" alt="Screen Shot 2022-03-07 at 9 53 46 AM" src="https://user-images.githubusercontent.com/88412646/157090203-4c6562e7-6d30-4614-a8c6-75a25fe97bc3.png">

<img width="506" alt="Screen Shot 2022-03-07 at 9 54 00 AM" src="https://user-images.githubusercontent.com/88412646/157090234-e0a666a4-7ac3-47c2-909e-baf773b283da.png">

<img width="480" alt="Screen Shot 2022-03-07 at 9 54 47 AM" src="https://user-images.githubusercontent.com/88412646/157090360-12685731-d41e-45e0-89e4-c92b268ab234.png">

<img width="497" alt="Screen Shot 2022-03-07 at 9 55 02 AM" src="https://user-images.githubusercontent.com/88412646/157090403-3cd20ddf-5a58-4b05-8755-e545b4c2e86e.png">

<img width="473" alt="Screen Shot 2022-03-07 at 9 55 20 AM" src="https://user-images.githubusercontent.com/88412646/157090451-c9cdfedf-9a44-44e0-aa85-fd9526d8a9ed.png">

## API
The API estimates the arrival delay of flights leaving Phoenix and Tucson, using two linear regressions that were refit on current flights:
- Takeoff: a forecast that only uses what is known once the plane is in the air. This is the one to use for prediction.
- Landed: the original six-variable model from `Airline_Model.ipynb`. It needs the delay causes, which BTS assigns after landing.

### Run it
```bash
pip install -r requirements.txt
uvicorn service.app:app          # docs at http://localhost:8000/docs
```
Or with Docker: `docker build -t az-arrival-delay . && docker run -p 8000:8000 az-arrival-delay`

The trained model is in `service/artifacts`, so the API works without retraining.

Before exposing the API publicly, set `API_KEY`. After this, every route except `/health` and the docs pages (`/docs`, `/redoc` and `/openapi.json`) needs the same value in the `X-API-Key` header, and answers 401 without it. However, if `API_KEY` is not set, the API is open and logs a warning when it starts.
```bash
API_KEY=choose-a-long-random-value uvicorn service.app:app
curl localhost:8000/model -H 'X-API-Key: choose-a-long-random-value'
```
With Docker, add `-e API_KEY=...` to `docker run`.

| Route | Purpose |
| --- | --- |
| `POST /predict/takeoff` | Forecast for a flight that has just taken off |
| `POST /predict` | Original model, for a flight that has landed late |
| `GET /model` | Coefficients, metrics and training period of both models |
| `GET /health` | Status |

```bash
curl localhost:8000/predict/takeoff -H 'content-type: application/json' -d '{"DepDelay": 40, "TaxiOut": 15, "CRSElapsedTime": 90, "Distance": 370}'
# {"predicted_arrival_delay_minutes":32.9,"at_least_15_minutes_late":true}

curl localhost:8000/predict -H 'content-type: application/json' -d '{"DepDelay": 30, "CarrierDelay": 25}'
# {"predicted_arrival_delay_minutes":28.4}
```

`CRSElapsedTime` is the scheduled duration in minutes. Do not subtract the local departure time from the local arrival time, since the destination may be in another time zone and most of Arizona does not observe daylight saving time.

### Retrain on current data
`python -m service.train` finds the newest month on the [BTS on-time feed](https://www.transtats.bts.gov/), tests on it, and trains on the 12 months before it. Use `--months` to change that. Each month is a download of around 30 MB, which is kept in `.cache/bts`. BTS publishes about two months behind.

The `Retrain` workflow does this on the 28th of each month, since BTS has usually published by then. From here it runs the tests and commits the new model to the default branch. You can also start it from the Actions tab. However, it fails and keeps the old model when:
- a download fails, or a month has less than half the usual number of flights or none from one airport
- the average error grows by more than half
- the new model's error is over 10% higher than the old model's on the same flights
- the takeoff model's error is over 10% higher than that of the simple rule described below

After a new model is committed, redeploy the API to pick it up.

### What the accuracy means
Both models were trained on October 2025 to September 2026 and tested on October 2026. Retraining does not update this section, so see `GET /model` for the current figures.

| Model | Flights | R² | Average error |
| --- | --- | --- | --- |
| Takeoff | All completed flights | 0.963 | 6.7 minutes |
| Landed | Arrived late | 0.996 | 3.0 minutes |

Though the landed model has the higher R², it explains delays more than it predicts them. This is because the five causes add up to the arrival delay for arrivals 15 or more minutes late. With only the departure delay, its R² is 0.935 and its average error is 11.4 minutes. The two rows also cover different flights, so they should not be compared directly.

Most of the takeoff forecast comes from the departure delay itself. Because of this, we compare it with simpler forecasts on the same October flights:

| Forecast | Average error | Right about 15 or more minutes late |
| --- | --- | --- |
| Always "not late" | | 73.3% |
| Departure delay, unchanged | 11.0 minutes | 89.9% |
| Departure delay less the time usually made up | 9.1 minutes | 91.6% |
| Simple rule: departure delay plus taxi time, less the time usually made up | 7.1 minutes | 93.5% |
| Takeoff model | 6.7 minutes | 94.1% |

The takeoff model caught 87% of the flights that arrived 15 or more minutes late, and 90% of its late forecasts were right. When trained and tested the same way on July, August and September 2026, its average error was 6.4 to 6.7 minutes. However, in those months it only caught 81% to 82% of late flights, and its forecasts were 0.1 to 2.4 minutes too low on average. The forecast is a single number with no range, and it was trained only on domestic flights from Phoenix and Tucson.

### Tests
`pip install pytest && python -m pytest tests`
